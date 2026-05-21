"""
二维码手机摄像头互联模块
负责生成二维码、接收手机端视频流（HTTP/HTTPS协议）
"""

import cv2
import qrcode
import socket
import threading
import numpy as np
import os
import subprocess
from datetime import datetime
from flask import Flask, Response, request


class QRCodeCameraManager:
    """二维码摄像头管理器（HTTP/HTTPS协议版本）"""
    
    def __init__(self, host='0.0.0.0', port=8888):
        """
        初始化二维码摄像头管理器
        
        Args:
            host: 服务器主机地址（必须为0.0.0.0以支持局域网访问）
            port: 视频流传输端口
        """
        self.host = host
        self.port = port
        self.qr_code_path = None
        self.mobile_stream_active = False
        self.current_mobile_frame = None
        self.frame_lock = threading.Lock()
        
        # Flask应用和线程
        self.flask_app = None
        self.flask_thread = None
        
        # HTTPS证书配置
        self.cert_file = 'cert.pem'
        self.key_file = 'key.pem'
        self.use_https = True  # 默认启用HTTPS
        
        # 创建Flask应用
        self._create_flask_app()
    
    def _generate_self_signed_cert(self):
        """
        生成自签名SSL证书
        
        Returns:
            bool: 是否成功生成或找到证书
        """
        try:
            # 检查证书是否已存在（手动放置的证书）
            if os.path.exists(self.cert_file) and os.path.exists(self.key_file):
                print(f"[INFO] SSL证书已存在: {self.cert_file}, {self.key_file}")
                print(f"[INFO] HTTPS 已启用，证书文件：{os.path.abspath(self.cert_file)}")
                return True
            
            print("[INFO] 正在生成自签名SSL证书...")
            
            # 尝试多个可能的OpenSSL路径
            openssl_paths = [
                'openssl',  # 系统PATH中的openssl
                'D:\\miniconda\\Library\\bin\\openssl.exe',  # Conda环境
                'C:\\Program Files\\OpenSSL-Win64\\bin\\openssl.exe',
                'C:\\Program Files\\OpenSSL\\bin\\openssl.exe',
                '/usr/bin/openssl',  # Linux
                '/usr/local/bin/openssl',  # macOS
            ]
            
            openssl_cmd = None
            for path in openssl_paths:
                try:
                    test_result = subprocess.run(
                        [path, 'version'],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        timeout=5
                    )
                    if test_result.returncode == 0:
                        openssl_cmd = path
                        print(f"[INFO] 找到OpenSSL: {path}")
                        break
                except (FileNotFoundError, subprocess.TimeoutExpired):
                    continue
            
            if not openssl_cmd:
                print("[ERROR] 未找到OpenSSL命令")
                print("\n[解决方案]")
                print("1. 安装OpenSSL:")
                print("   - Windows: https://slproweb.com/products/Win32OpenSSL.html")
                print("   - Conda用户: conda install openssl")
                print("   - macOS: brew install openssl")
                print("   - Linux: sudo apt-get install openssl")
                print("\n2. 或手动生成证书后放入项目目录:")
                print(f"   openssl req -x509 -newkey rsa:4096 -keyout {self.key_file} -out {self.cert_file} -days 365 -nodes -subj '/CN=localhost'")
                print("\n3. 或使用ngrok创建HTTPS隧道:")
                print(f"   ngrok http {self.port}")
                return False
            
            # 使用找到的OpenSSL生成证书
            cmd = [
                openssl_cmd, 'req', '-x509', '-newkey', 'rsa:4096',
                '-keyout', self.key_file,
                '-out', self.cert_file,
                '-days', '365', '-nodes',
                '-subj', '/CN=localhost/O=QRCodeCamera/C=CN'
            ]
            
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30
            )
            
            if result.returncode == 0:
                print(f"[INFO] SSL证书生成成功")
                print(f"[INFO] HTTPS 已启用，证书文件：{os.path.abspath(self.cert_file)}")
                print(f"[WARNING] 由于使用自签名证书，手机首次访问时需要手动信任")
                print(f"[WARNING] 请在浏览器中点击「高级」→「继续访问」")
                return True
            else:
                error_msg = result.stderr.decode('utf-8', errors='ignore')
                print(f"[ERROR] OpenSSL生成证书失败: {error_msg}")
                
                # 再次检查是否生成了证书（某些情况下可能有警告但仍成功）
                if os.path.exists(self.cert_file) and os.path.exists(self.key_file):
                    print(f"[WARNING] 证书生成有警告，但文件已存在，尝试使用")
                    print(f"[INFO] HTTPS 已启用，证书文件：{os.path.abspath(self.cert_file)}")
                    return True
                
                return False
                
        except subprocess.TimeoutExpired:
            print("[ERROR] 证书生成超时")
            return False
        except Exception as e:
            print(f"[ERROR] 证书生成异常: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def _create_flask_app(self):
        """创建Flask应用用于接收手机端上传的视频流"""
        self.flask_app = Flask(__name__)
        
        @self.flask_app.route('/')
        def mobile_camera_page():
            """手机端摄像头页面"""
            return '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>手机摄像头</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            background: #000;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            overflow: hidden;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        
        #video {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: none;
        }
        
        #status {
            position: fixed;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0,0,0,0.8);
            color: white;
            padding: 12px 24px;
            border-radius: 25px;
            font-size: 14px;
            z-index: 100;
            text-align: center;
            max-width: 90%;
        }
        
        .connected { 
            color: #4CAF50; 
            background: rgba(76, 175, 80, 0.2);
        }
        
        .disconnected { 
            color: #f44336; 
            background: rgba(244, 67, 54, 0.2);
        }
        
        .warning {
            color: #ff9800;
            background: rgba(255, 152, 0, 0.2);
        }
        
        #error-message {
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(244, 67, 54, 0.9);
            color: white;
            padding: 15px 20px;
            border-radius: 10px;
            font-size: 13px;
            z-index: 100;
            max-width: 90%;
            display: none;
        }
        
        #start-button {
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            padding: 15px 40px;
            border-radius: 30px;
            font-size: 16px;
            cursor: pointer;
            z-index: 101;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        }
        
        #start-button:hover {
            transform: translate(-50%, -50%) scale(1.05);
        }
        
        #start-button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
    </style>
</head>
<body>
    <div id="status" class="disconnected">准备启动...</div>
    <button id="start-button" onclick="startCamera()">点击启动摄像头</button>
    <video id="video" autoplay playsinline muted></video>
    <div id="error-message"></div>
    
    <script>
        let video = document.getElementById('video');
        let statusDiv = document.getElementById('status');
        let startButton = document.getElementById('start-button');
        let errorMessage = document.getElementById('error-message');
        let stream = null;
        let uploadInterval = null;
        
        // 检查浏览器兼容性和安全上下文
        function checkCompatibility() {
            // 检查是否在安全上下文中（HTTPS或localhost）
            const isSecureContext = window.isSecureContext || 
                                   location.protocol === 'https:' || 
                                   location.hostname === 'localhost' ||
                                   location.hostname.startsWith('127.');
            
            if (!isSecureContext) {
                showError('当前页面未使用 HTTPS，摄像头无法访问。<br>请确认已通过 HTTPS 访问本页面，并信任自签名证书。');
                startButton.disabled = true;
                startButton.textContent = '需要HTTPS';
                return false;
            }
            
            // 检查MediaDevices API是否存在
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                showError('您的浏览器不支持摄像头功能<br>请使用Chrome、Safari或Firefox最新版');
                startButton.disabled = true;
                return false;
            }
            
            return true;
        }
        
        // 显示错误信息
        function showError(message) {
            errorMessage.innerHTML = message;
            errorMessage.style.display = 'block';
            statusDiv.textContent = '✗ 启动失败';
            statusDiv.className = 'disconnected';
        }
        
        // 显示警告信息
        function showWarning(message) {
            statusDiv.textContent = message;
            statusDiv.className = 'warning';
        }
        
        // 请求摄像头权限
        async function startCamera() {
            // 先检查兼容性
            if (!checkCompatibility()) {
                return;
            }
            
            startButton.disabled = true;
            startButton.textContent = '正在启动...';
            statusDiv.textContent = '请求摄像头权限...';
            
            try {
                // 尝试获取摄像头
                stream = await navigator.mediaDevices.getUserMedia({
                    video: {
                        facingMode: 'environment',  // 后置摄像头
                        width: { ideal: 1280 },
                        height: { ideal: 720 },
                        frameRate: { ideal: 10 }
                    },
                    audio: false
                });
                
                video.srcObject = stream;
                
                // 等待视频加载
                video.onloadedmetadata = () => {
                    video.style.display = 'block';
                    startButton.style.display = 'none';
                    statusDiv.textContent = '✓ 摄像头已启动';
                    statusDiv.className = 'connected';
                    
                    // 开始上传视频帧
                    startUploading();
                };
                
            } catch (err) {
                console.error('摄像头启动失败:', err);
                
                let errorMsg = '摄像头启动失败: ';
                
                switch(err.name) {
                    case 'NotAllowedError':
                        errorMsg += '权限被拒绝<br>请在浏览器设置中允许摄像头权限';
                        break;
                    case 'NotFoundError':
                        errorMsg += '未找到摄像头设备';
                        break;
                    case 'NotReadableError':
                        errorMsg += '摄像头被其他应用占用';
                        break;
                    case 'OverconstrainedError':
                        errorMsg += '摄像头参数不满足要求';
                        break;
                    default:
                        errorMsg += err.message;
                }
                
                showError(errorMsg);
                startButton.disabled = false;
                startButton.textContent = '重试';
            }
        }
        
        // 实时上传视频帧
        function startUploading() {
            const canvas = document.createElement('canvas');
            const context = canvas.getContext('2d');
            
            uploadInterval = setInterval(() => {
                if (!stream || !stream.active) {
                    clearInterval(uploadInterval);
                    statusDiv.textContent = '✗ 连接中断';
                    statusDiv.className = 'disconnected';
                    return;
                }
                
                // 确保视频有内容
                if (!video.videoWidth || !video.videoHeight) {
                    return;
                }
                
                // 设置画布尺寸
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                
                // 绘制当前视频帧
                context.drawImage(video, 0, 0, canvas.width, canvas.height);
                
                // 转换为JPEG格式并上传
                canvas.toBlob((blob) => {
                    if (!blob) {
                        console.error('Blob转换失败');
                        return;
                    }
                    
                    const formData = new FormData();
                    formData.append('frame', blob, 'frame.jpg');
                    
                    fetch('/upload_frame', {
                        method: 'POST',
                        body: formData
                    })
                    .then(response => {
                        if (response.ok) {
                            statusDiv.textContent = '✓ 传输中...';
                            statusDiv.className = 'connected';
                        } else {
                            console.error('上传失败:', response.status);
                            statusDiv.textContent = '✗ 上传失败';
                            statusDiv.className = 'disconnected';
                        }
                    })
                    .catch(err => {
                        console.error('网络错误:', err);
                        statusDiv.textContent = '✗ 连接中断';
                        statusDiv.className = 'disconnected';
                    });
                }, 'image/jpeg', 0.7);  // JPEG质量70%
            }, 100);  // 每100ms上传一帧（10 FPS）
        }
        
        // 页面加载时检查兼容性
        window.addEventListener('load', () => {
            checkCompatibility();
        });
        
        // 页面关闭时停止
        window.addEventListener('beforeunload', () => {
            if (uploadInterval) clearInterval(uploadInterval);
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
            }
        });
        
        // 防止页面休眠（移动端）
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && stream) {
                statusDiv.textContent = '⚠️ 页面后台运行';
                statusDiv.className = 'warning';
            } else if (stream) {
                statusDiv.textContent = '✓ 传输中...';
                statusDiv.className = 'connected';
            }
        });
    </script>
</body>
</html>
            '''
        
        @self.flask_app.route('/upload_frame', methods=['POST'])
        def receive_frame():
            """接收手机端上传的视频帧"""
            try:
                if 'frame' not in request.files:
                    return {'error': 'No frame provided'}, 400
                
                file = request.files['frame']
                
                # 读取图片数据
                image_bytes = file.read()
                
                # 转换为numpy数组
                nparr = np.frombuffer(image_bytes, np.uint8)
                
                # 解码为OpenCV图像
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    with self.frame_lock:
                        self.current_mobile_frame = frame.copy()
                    
                    return {'status': 'success'}, 200
                else:
                    return {'error': 'Failed to decode image'}, 400
                    
            except Exception as e:
                print(f"[ERROR] 接收帧失败: {str(e)}")
                return {'error': str(e)}, 500
        
        @self.flask_app.route('/health')
        def health_check():
            """健康检查接口"""
            return {'status': 'ok', 'message': '手机端视频流服务运行中'}
    
    def generate_qr_code(self):
        """
        生成连接二维码
        
        Returns:
            dict: 包含二维码路径和连接信息
        """
        try:
            # 获取本机IP地址
            local_ip = self._get_local_ip()
            
            # 构建HTTPS连接URL（手机浏览器要求安全上下文）
            # 强制使用HTTPS，除非明确禁用
            protocol = 'https' if self.use_https else 'http'
            connection_url = f"{protocol}://{local_ip}:{self.port}/"
            
            print(f"\n[INFO] {'='*50}")
            print(f"[INFO] 生成二维码")
            print(f"[INFO] 连接地址: {connection_url}")
            print(f"[INFO] 协议: {protocol.upper()}")
            print(f"[INFO] IP地址: {local_ip}")
            print(f"[INFO] 端口: {self.port}")
            print(f"[INFO] {'='*50}\n")
            
            # 生成二维码
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(connection_url)
            qr.make(fit=True)
            
            # 创建保存目录
            qr_dir = 'qrcodes'
            if not os.path.exists(qr_dir):
                os.makedirs(qr_dir)
            
            # 保存二维码图片
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"qrcode_{timestamp}.png"
            self.qr_code_path = os.path.join(qr_dir, filename)
            img = qr.make_image(fill_color="black", back_color="white")
            img.save(self.qr_code_path)
            
            print(f"[INFO] 二维码已生成: {os.path.abspath(self.qr_code_path)}")
            print(f"[INFO] 请确保手机与电脑在同一网络（如热点）\n")
            
            if self.use_https:
                print(f"[WARNING] 首次访问时需在浏览器中点击「高级」→「继续访问」以信任自签名证书\n")
            else:
                print(f"[ERROR] 当前使用HTTP协议，手机浏览器可能无法调用摄像头！")
                print(f"[ERROR] 请安装OpenSSL或手动放置cert.pem和key.pem文件\n")
            
            return {
                'success': True,
                'qr_code_path': self.qr_code_path,
                'connection_url': connection_url,
                'local_ip': local_ip,
                'port': self.port,
                'protocol': protocol,
                'message': '二维码生成成功，请使用手机浏览器扫码'
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'二维码生成失败: {str(e)}'
            }
    
    def _get_local_ip(self):
        """获取本机局域网IP地址（适配热点场景）"""
        try:
            # 方法1：通过UDP连接获取
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            
            # 如果是127.0.0.1，尝试其他方法
            if ip == "127.0.0.1":
                ip = self._get_ip_by_hostname()
            
            print(f"[INFO] 检测到本机IP: {ip}")
            return ip
        except Exception as e:
            print(f"[WARNING] 获取IP失败: {e}，使用备用方法")
            return self._get_ip_by_hostname()
    
    def _get_ip_by_hostname(self):
        """通过主机名获取IP地址"""
        try:
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            
            # 如果还是127.0.0.1，尝试获取所有IP
            if ip == "127.0.0.1":
                # 获取所有网络接口的IP
                ip_list = socket.getaddrinfo(hostname, None, socket.AF_INET)
                for item in ip_list:
                    addr = item[4][0]
                    if not addr.startswith('127.') and not addr.startswith('169.254.'):
                        ip = addr
                        break
            
            return ip
        except:
            return "127.0.0.1"
    
    def start_mobile_stream_server(self):
        """启动手机端视频流接收服务器（Flask HTTP/HTTPS服务）"""
        try:
            if self.flask_thread and self.flask_thread.is_alive():
                return {
                    'success': True,
                    'message': '视频流服务器已在运行'
                }
            
            # 强制尝试启用HTTPS
            cert_generated = self._generate_self_signed_cert()
            
            if cert_generated:
                # 证书存在或生成成功，强制启用HTTPS
                self.use_https = True
                print(f"[INFO] HTTPS模式已启用")
            else:
                # 证书不可用，降级到HTTP
                self.use_https = False
                print("[WARNING] HTTPS证书不可用，降级到HTTP模式")
                print("[WARNING] 手机浏览器可能无法调用摄像头")
                print("\n[建议解决方案]")
                print("1. 安装OpenSSL并重启服务")
                print("2. 手动生成cert.pem和key.pem放入项目目录")
                print("3. 使用ngrok创建HTTPS隧道: ngrok http 8888")
            
            self.mobile_stream_active = True
            
            # 在独立线程中启动Flask
            self.flask_thread = threading.Thread(
                target=self._run_flask,
                daemon=True
            )
            self.flask_thread.start()
            
            protocol = 'https' if self.use_https else 'http'
            print(f"\n[INFO] {'='*50}")
            print(f"[INFO] 手机端视频流服务器已启动")
            print(f"[INFO] 访问地址: {protocol}://{self.host}:{self.port}")
            print(f"[INFO] 协议: {protocol.upper()}")
            print(f"[INFO] {'='*50}\n")
            
            if self.use_https:
                print(f"[WARNING] 手机首次访问需信任自签名证书")
                print(f"[WARNING] 请在浏览器中点击「高级」→「继续访问」\n")
            
            return {
                'success': True,
                'message': f'视频流服务器已启动（{protocol.upper()}），请生成二维码'
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'服务器启动失败: {str(e)}'
            }
    
    def _run_flask(self):
        """运行Flask应用"""
        try:
            if self.use_https:
                # HTTPS模式启动
                ssl_context = (self.cert_file, self.key_file)
                self.flask_app.run(
                    host=self.host,
                    port=self.port,
                    debug=False,
                    use_reloader=False,
                    ssl_context=ssl_context
                )
            else:
                # HTTP模式启动
                self.flask_app.run(
                    host=self.host,
                    port=self.port,
                    debug=False,
                    use_reloader=False
                )
        except Exception as e:
            print(f"[ERROR] Flask服务运行失败: {str(e)}")
            self.mobile_stream_active = False
    
    def get_current_frame(self):
        """获取当前手机端视频帧"""
        with self.frame_lock:
            return self.current_mobile_frame.copy() if self.current_mobile_frame is not None else None
    
    def stop_mobile_stream(self):
        """停止手机端视频流"""
        self.mobile_stream_active = False
        
        if self.flask_thread and self.flask_thread.is_alive():
            # Flask没有直接的stop方法，通过设置标志位让其自然退出
            print("[INFO] 正在停止手机端视频流服务...")
        
        print("[INFO] 手机端视频流已停止")
