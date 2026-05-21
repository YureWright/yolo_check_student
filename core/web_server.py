"""
Web服务模块
提供前端界面访问支持
"""

from flask import Flask, render_template, Response, jsonify, request
from flask_cors import CORS
import cv2
import threading
import time
from datetime import datetime
import json
import os


class WebServer:
    """Web服务器类"""
    
    def __init__(self, detector=None, counter=None, log_manager=None, roll_call_manager=None, face_recognizer=None, qrcode_camera_manager=None, sign_sheet_generator=None, face_import_manager=None):
        """
        初始化Web服务器
        
        Args:
            detector: YOLO检测器实例
            counter: 人数计数器实例
            log_manager: 日志管理器实例
            roll_call_manager: 随机点名管理器实例（可选）
            face_recognizer: 人脸识别器实例（可选）
            qrcode_camera_manager: 二维码摄像头管理器实例（可选）
            sign_sheet_generator: 签到表生成器实例（可选）
            face_import_manager: 人脸导入管理器实例（可选）
        """
        self.app = Flask(__name__, 
                        template_folder='../frontend/templates',
                        static_folder='../frontend/static')
        CORS(self.app)
        
        self.detector = detector
        self.counter = counter
        self.log_manager = log_manager
        self.roll_call_manager = roll_call_manager
        self.face_recognizer = face_recognizer
        self.qrcode_camera_manager = qrcode_camera_manager
        self.sign_sheet_generator = sign_sheet_generator
        self.face_import_manager = face_import_manager
        
        # 摄像头控制
        self.camera_active = False
        self.current_frame = None
        self.current_boxes = []
        self.current_confidences = []
        self.frame_lock = threading.Lock()
        
        # 统计数据
        self.session_stats = {
            'start_time': None,
            'end_time': None,
            'max_count': 0,
            'min_count': float('inf'),
            'average_count': 0,
            'total_frames': 0,
            'duration': 0,
            'count_history': []
        }
        
        # 注册静态文件路由（用于访问点名图片、签到照片等）
        self._register_static_routes()
        
        # 注册路由
        self._register_routes()
    
    def _register_static_routes(self):
        """注册静态文件路由"""
        import os
        
        @self.app.route('/roll_call_images/<path:filename>')
        def serve_roll_call_image(filename):
            """提供点名图片访问"""
            from flask import send_from_directory
            roll_call_dir = os.path.join(os.getcwd(), 'roll_call_images')
            return send_from_directory(roll_call_dir, filename)
        
        @self.app.route('/sign_records/photos/<path:filename>')
        def serve_sign_photo(filename):
            """提供签到现场照片访问"""
            from flask import send_from_directory
            photo_dir = os.path.join(os.getcwd(), 'sign_records', 'photos')
            return send_from_directory(photo_dir, filename)
        
        @self.app.route('/sign_records/sheets/<path:filename>')
        def serve_sign_sheet(filename):
            """提供签到表下载"""
            from flask import send_from_directory
            sheet_dir = os.path.join(os.getcwd(), 'sign_records', 'sheets')
            return send_from_directory(sheet_dir, filename, as_attachment=True)
        
        @self.app.route('/qrcodes/<path:filename>')
        def serve_qrcode(filename):
            """提供二维码图片访问"""
            from flask import send_from_directory
            qr_dir = os.path.join(os.getcwd(), 'qrcodes')
            return send_from_directory(qr_dir, filename)
        
        @self.app.route('/temp_faces/<path:filename>')
        def serve_temp_face(filename):
            """提供临时人脸图片访问"""
            from flask import send_from_directory
            temp_dir = os.path.join(os.getcwd(), 'temp_faces')
            return send_from_directory(temp_dir, filename)
    
    def _register_routes(self):
        """注册路由"""
        
        @self.app.route('/')
        def index():
            """主页"""
            return render_template('index.html')
        
        @self.app.route('/api/start', methods=['POST'])
        def start_detection():
            """开始检测"""
            if not self.camera_active:
                self.camera_active = True
                self.session_stats['start_time'] = datetime.now().isoformat()
                self.session_stats['count_history'] = []
                
                # 启动摄像头线程
                thread = threading.Thread(target=self._camera_loop)
                thread.daemon = True
                thread.start()
                
                return jsonify({'status': 'started', 'message': '检测已开始'})
            else:
                return jsonify({'status': 'already_running', 'message': '检测已在运行中'})
        
        @self.app.route('/api/stop', methods=['POST'])
        def stop_detection():
            """停止检测"""
            if self.camera_active:
                self.camera_active = False
                self.session_stats['end_time'] = datetime.now().isoformat()
                
                # 计算统计信息
                if self.session_stats['count_history']:
                    counts = [h['count'] for h in self.session_stats['count_history']]
                    self.session_stats['max_count'] = max(counts)
                    self.session_stats['min_count'] = min(counts)
                    self.session_stats['average_count'] = sum(counts) / len(counts)
                    self.session_stats['total_frames'] = len(counts)
                
                # 计算时长
                start = datetime.fromisoformat(self.session_stats['start_time'])
                end = datetime.fromisoformat(self.session_stats['end_time'])
                self.session_stats['duration'] = (end - start).total_seconds()
                
                return jsonify({'status': 'stopped', 'message': '检测已停止'})
            else:
                return jsonify({'status': 'not_running', 'message': '检测未运行'})
        
        @self.app.route('/api/video_feed')
        def video_feed():
            """视频流"""
            return Response(self._generate_frames(),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
        
        @self.app.route('/api/stats')
        def get_stats():
            """获取统计数据"""
            stats = {
                'current_count': self.counter.current_count if self.counter else 0,
                'max_count': self.session_stats['max_count'],
                'min_count': self.session_stats['min_count'] if self.session_stats['min_count'] != float('inf') else 0,
                'average_count': self.session_stats['average_count'],
                'fps': self.counter.get_statistics()['fps'] if self.counter else 0,
                'is_running': self.camera_active,
                'session_duration': self.session_stats['duration']
            }
            return jsonify(stats)
        
        @self.app.route('/api/export_report', methods=['POST'])
        def export_report():
            """导出报告"""
            try:
                data = request.json
                report_format = data.get('format', 'json')
                
                if report_format == 'json':
                    return self._export_json_report()
                elif report_format == 'excel':
                    return self._export_excel_report()
                else:
                    return jsonify({'status': 'error', 'message': '不支持的格式'})
                    
            except Exception as e:
                if self.log_manager:
                    self.log_manager.log_exception(e, "导出报告")
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/session_data')
        def get_session_data():
            """获取会话数据"""
            return jsonify({
                'stats': self.session_stats,
                'history': self.session_stats['count_history'][-100:]  # 最近100条记录
            })
        
        # ==================== 随机点名 API ====================
        
        @self.app.route('/api/roll_call', methods=['POST'])
        def roll_call():
            """随机点名"""
            if not self.roll_call_manager:
                return jsonify({'status': 'error', 'message': '点名功能未初始化'})
            
            try:
                with self.frame_lock:
                    frame = self.current_frame.copy() if self.current_frame is not None else None
                    boxes = self.current_boxes.copy() if self.current_boxes else []
                    confidences = self.current_confidences.copy() if self.current_confidences else []
                
                # 调试日志
                print(f"[DEBUG] 点名请求 - Frame: {frame is not None}, Boxes: {len(boxes)}, Confidences: {len(confidences)}")
                
                if frame is None:
                    print("[ERROR] 摄像头未启动")
                    return jsonify({'status': 'error', 'message': '摄像头未启动'})
                
                if len(boxes) == 0:
                    print("[WARNING] 未检测到人员")
                    return jsonify({'status': 'error', 'message': '未检测到人员，无法点名'})
                
                # 执行随机点名
                result = self.roll_call_manager.select_random_person(frame, boxes, confidences)
                
                print(f"[DEBUG] 点名结果: {result}")
                
                if result['success']:
                    print(f"[SUCCESS] 点名成功: {result['image_path']}")
                    return jsonify({
                        'status': 'success',
                        'image_path': result['image_path'],
                        'person_index': result['person_index'],
                        'confidence': result['confidence'],
                        'message': result['message']
                    })
                else:
                    print(f"[ERROR] 点名失败: {result['message']}")
                    return jsonify({
                        'status': 'error',
                        'message': result['message']
                    })
                    
            except Exception as e:
                print(f"[EXCEPTION] 点名异常: {str(e)}")
                import traceback
                traceback.print_exc()
                if self.log_manager:
                    self.log_manager.log_exception(e, "随机点名")
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/roll_call/image')
        def get_roll_call_image():
            """获取当前点名图片"""
            if not self.roll_call_manager:
                return jsonify({'status': 'error', 'message': '点名功能未初始化'})
            
            image_path = self.roll_call_manager.get_current_image()
            
            if image_path and os.path.exists(image_path):
                return jsonify({
                    'status': 'success',
                    'image_path': image_path
                })
            else:
                return jsonify({
                    'status': 'no_image',
                    'message': '暂无点名图片'
                })
        
        @self.app.route('/api/roll_call/clear', methods=['POST'])
        def clear_roll_call():
            """清除点名缓存"""
            if not self.roll_call_manager:
                return jsonify({'status': 'error', 'message': '点名功能未初始化'})
            
            success = self.roll_call_manager.clear_cache()
            return jsonify({
                'status': 'success' if success else 'error',
                'message': '缓存已清除' if success else '清除失败'
            })
        
        # ==================== 人脸识别 API ====================
        
        @self.app.route('/api/face/train', methods=['POST'])
        def train_face_recognizer():
            """训练人脸识别器"""
            if not self.face_recognizer:
                return jsonify({'status': 'error', 'message': '人脸识别功能未初始化'})
            
            try:
                result = self.face_recognizer.train_from_database()
                return jsonify(result)
            except Exception as e:
                if self.log_manager:
                    self.log_manager.log_exception(e, "人脸训练")
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/face/recognize', methods=['POST'])
        def recognize_faces():
            """识别人脸"""
            if not self.face_recognizer:
                return jsonify({'status': 'error', 'message': '人脸识别功能未初始化'})
            
            try:
                with self.frame_lock:
                    frame = self.current_frame.copy() if self.current_frame is not None else None
                
                if frame is None:
                    print("[ERROR] 摄像头未启动")
                    return jsonify({'status': 'error', 'message': '摄像头未启动'})
                
                print(f"[DEBUG] 开始人脸识别 - 帧尺寸: {frame.shape}")
                
                # 执行识别
                results = self.face_recognizer.detect_and_recognize(frame)
                
                print(f"[DEBUG] 识别完成 - 检测到 {len(results)} 个人脸")
                
                return jsonify({
                    'status': 'success',
                    'results': results,
                    'face_count': int(len(results))
                })
                
            except Exception as e:
                print(f"[EXCEPTION] 人脸识别异常: {str(e)}")
                import traceback
                traceback.print_exc()
                if self.log_manager:
                    self.log_manager.log_exception(e, "人脸识别")
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/face/database/info', methods=['GET'])
        def get_face_database_info():
            """获取人脸数据库信息"""
            if not self.face_recognizer:
                return jsonify({'status': 'error', 'message': '人脸识别功能未初始化'})
            
            faces = self.face_recognizer.face_db.get_all_faces()
            return jsonify({
                'status': 'success',
                'faces': faces,
                'total_count': int(len(faces))
            })
        
        @self.app.route('/api/face/database/add', methods=['POST'])
        def add_face_to_database():
            """添加人脸到数据库"""
            if not self.face_recognizer:
                return jsonify({'status': 'error', 'message': '人脸识别功能未初始化'})
            
            try:
                data = request.json
                name = data.get('name')
                student_id = data.get('student_id')
                
                if not name or not student_id:
                    return jsonify({'status': 'error', 'message': '姓名和学号不能为空'})
                
                # 从当前帧截取人脸（简化版，实际应使用人脸检测）
                with self.frame_lock:
                    frame = self.current_frame.copy() if self.current_frame is not None else None
                
                if frame is None:
                    return jsonify({'status': 'error', 'message': '摄像头未启动'})
                
                # 这里简化处理，实际应该先检测人脸再添加
                # 暂时返回提示
                return jsonify({
                    'status': 'info',
                    'message': '请使用专门的人脸录入功能添加人脸'
                })
                
            except Exception as e:
                if self.log_manager:
                    self.log_manager.log_exception(e, "添加人脸")
                return jsonify({'status': 'error', 'message': str(e)})
        
        # ==================== v1.4 二维码手机摄像头 API ====================
        
        @self.app.route('/api/qrcode/generate', methods=['POST'])
        def generate_qr_code():
            """生成二维码"""
            if not self.qrcode_camera_manager:
                return jsonify({'status': 'error', 'message': '二维码功能未初始化'})
            
            try:
                result = self.qrcode_camera_manager.generate_qr_code()
                return jsonify(result)
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/qrcode/start_server', methods=['POST'])
        def start_qr_server():
            """启动手机端视频流服务器"""
            if not self.qrcode_camera_manager:
                return jsonify({'status': 'error', 'message': '二维码功能未初始化'})
            
            try:
                result = self.qrcode_camera_manager.start_mobile_stream_server()
                if result['success']:
                    self.qrcode_camera_manager.mobile_stream_active = True
                return jsonify(result)
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/qrcode/stop_server', methods=['POST'])
        def stop_qr_server():
            """停止手机端视频流服务器"""
            if not self.qrcode_camera_manager:
                return jsonify({'status': 'error', 'message': '二维码功能未初始化'})
            
            try:
                self.qrcode_camera_manager.stop_mobile_stream()
                return jsonify({'status': 'success', 'message': '服务器已停止'})
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/qrcode/frame')
        def get_qr_frame():
            """获取手机端视频帧"""
            if not self.qrcode_camera_manager:
                return jsonify({'status': 'error', 'message': '二维码功能未初始化'})
            
            frame = self.qrcode_camera_manager.get_current_frame()
            
            if frame is not None:
                ret, buffer = cv2.imencode('.jpg', frame)
                if ret:
                    from flask import Response
                    return Response(buffer.tobytes(), mimetype='image/jpeg')
            
            return jsonify({'status': 'no_frame', 'message': '暂无手机端画面'})
        
        # ==================== v1.4 签到表生成 API ====================
        
        @self.app.route('/api/sign_sheet/generate', methods=['POST'])
        def generate_sign_sheet():
            """生成签到表和现场照片"""
            if not self.sign_sheet_generator or not self.face_recognizer:
                return jsonify({'status': 'error', 'message': '签到功能未初始化'})
            
            try:
                with self.frame_lock:
                    frame = self.current_frame.copy() if self.current_frame is not None else None
                
                result = self.sign_sheet_generator.generate_sign_sheet(
                    self.face_recognizer, 
                    frame
                )
                
                return jsonify(result)
            except Exception as e:
                print(f"[EXCEPTION] 签到表生成异常: {str(e)}")
                import traceback
                traceback.print_exc()
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/sign_sheet/list', methods=['GET'])
        def get_sign_sheet_list():
            """获取签到记录列表"""
            if not self.sign_sheet_generator:
                return jsonify({'status': 'error', 'message': '签到功能未初始化'})
            
            try:
                records = self.sign_sheet_generator.get_sign_records_list()
                return jsonify({
                    'status': 'success',
                    'records': records,
                    'total': len(records)
                })
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        # ==================== v1.4 人脸批量导入 API ====================
        
        @self.app.route('/api/face_import/extract', methods=['POST'])
        def extract_unmatched_faces():
            """提取未匹配的人脸"""
            if not self.face_import_manager or not self.face_recognizer:
                return jsonify({'status': 'error', 'message': '人脸导入功能未初始化'})
            
            try:
                with self.frame_lock:
                    frame = self.current_frame.copy() if self.current_frame is not None else None
                
                if frame is None:
                    return jsonify({'status': 'error', 'message': '摄像头未启动'})
                
                # 先执行人脸识别
                recognition_results = self.face_recognizer.detect_and_recognize(frame)
                
                # 提取未匹配的人脸
                unmatched = self.face_import_manager.extract_unmatched_faces(frame, recognition_results)
                
                return jsonify({
                    'status': 'success',
                    'unmatched_faces': unmatched,
                    'count': len(unmatched)
                })
            except Exception as e:
                print(f"[EXCEPTION] 人脸提取异常: {str(e)}")
                import traceback
                traceback.print_exc()
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/face_import/add_new', methods=['POST'])
        def add_new_person():
            """添加全新人员"""
            if not self.face_import_manager:
                return jsonify({'status': 'error', 'message': '人脸导入功能未初始化'})
            
            try:
                data = request.json
                temp_id = data.get('temp_id')
                name = data.get('name')
                student_id = data.get('student_id')
                extra_info = data.get('extra_info', {})
                
                if not all([temp_id, name, student_id]):
                    return jsonify({'status': 'error', 'message': '缺少必要参数'})
                
                result = self.face_import_manager.add_new_person(
                    temp_id, name, student_id, extra_info
                )
                
                return jsonify(result)
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/face_import/add_sample', methods=['POST'])
        def add_sample_to_existing():
            """为已有人员添加样本"""
            if not self.face_import_manager:
                return jsonify({'status': 'error', 'message': '人脸导入功能未初始化'})
            
            try:
                data = request.json
                temp_id = data.get('temp_id')
                existing_face_id = data.get('existing_face_id')
                
                if not all([temp_id, existing_face_id]):
                    return jsonify({'status': 'error', 'message': '缺少必要参数'})
                
                result = self.face_import_manager.add_sample_to_existing(
                    temp_id, existing_face_id
                )
                
                return jsonify(result)
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/face_import/pending', methods=['GET'])
        def get_pending_faces():
            """获取待处理的人脸列表"""
            if not self.face_import_manager:
                return jsonify({'status': 'error', 'message': '人脸导入功能未初始化'})
            
            try:
                pending = self.face_import_manager.get_pending_faces()
                return jsonify({
                    'status': 'success',
                    'pending_faces': pending,
                    'count': len(pending)
                })
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
        
        @self.app.route('/api/face_import/clear', methods=['POST'])
        def clear_pending_faces():
            """清空待处理的人脸"""
            if not self.face_import_manager:
                return jsonify({'status': 'error', 'message': '人脸导入功能未初始化'})
            
            try:
                success = self.face_import_manager.clear_pending_faces()
                return jsonify({
                    'status': 'success' if success else 'error',
                    'message': '已清空待处理人脸'
                })
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)})
    
    def _camera_loop(self):
        """摄像头循环"""
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            self.log_manager.error("无法打开摄像头") if self.log_manager else print("无法打开摄像头")
            self.camera_active = False
            return
        
        while self.camera_active:
            ret, frame = cap.read()
            
            if not ret:
                continue
            
            # 初始化默认值
            boxes = []
            confidences = []
            person_count = 0
            
            # 执行检测
            if self.detector:
                try:
                    results = self.detector.detect(frame)
                    boxes, confidences, person_count = self.detector.process_detections(results)
                    
                    # 更新计数器
                    if self.counter:
                        self.counter.update_count(person_count)
                    
                    # 绘制检测框
                    frame = self.detector.draw_detections(frame, boxes, confidences)
                    
                    # 记录历史
                    self.session_stats['count_history'].append({
                        'timestamp': datetime.now().isoformat(),
                        'count': person_count
                    })
                    
                except Exception as e:
                    if self.log_manager:
                        self.log_manager.log_exception(e, "摄像头循环检测")
            
            # 保存当前帧
            with self.frame_lock:
                self.current_frame = frame.copy()
                self.current_boxes = boxes
                self.current_confidences = confidences
            
            time.sleep(0.03)  # 约30FPS
        
        cap.release()
    
    def _generate_frames(self):
        """生成视频帧"""
        while True:
            if self.camera_active and self.current_frame is not None:
                with self.frame_lock:
                    # 编码为JPEG
                    ret, buffer = cv2.imencode('.jpg', self.current_frame)
                    if ret:
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\r\n'
                              b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            else:
                # 返回空白图像
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                blank[:] = (50, 50, 50)
                ret, buffer = cv2.imencode('.jpg', blank)
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                      b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            time.sleep(0.03)
    
    def _export_json_report(self):
        """导出JSON格式报告"""
        from core.logger import LogManager
        
        # 生成报告文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp}.json"
        filepath = os.path.join('reports', filename)
        
        # 创建reports目录
        if not os.path.exists('reports'):
            os.makedirs('reports')
        
        # 构建报告数据
        report_data = {
            'report_title': 'YOLO实时上课人数统计报告',
            'generated_at': datetime.now().isoformat(),
            'session_info': {
                'start_time': self.session_stats['start_time'],
                'end_time': self.session_stats['end_time'],
                'duration_seconds': self.session_stats['duration']
            },
            'statistics': {
                'max_count': self.session_stats['max_count'],
                'min_count': self.session_stats['min_count'] if self.session_stats['min_count'] != float('inf') else 0,
                'average_count': self.session_stats['average_count'],
                'total_frames': self.session_stats['total_frames']
            },
            'detailed_data': {
                'count_history': self.session_stats['count_history']
            }
        }
        
        # 保存报告
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        
        if self.log_manager:
            self.log_manager.info(f"报告已导出: {filepath}")
        
        return jsonify({
            'status': 'success',
            'filename': filename,
            'filepath': filepath
        })
    
    def _export_excel_report(self):
        """导出Excel格式报告"""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, PatternFill
        except ImportError:
            return jsonify({'status': 'error', 'message': '请安装openpyxl库: pip install openpyxl'})
        
        # 生成报告文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp}.xlsx"
        filepath = os.path.join('reports', filename)
        
        # 创建reports目录
        if not os.path.exists('reports'):
            os.makedirs('reports')
        
        # 创建工作簿
        wb = Workbook()
        ws = wb.active
        ws.title = "人数统计报告"
        
        # 标题样式
        title_font = Font(name='微软雅黑', size=16, bold=True)
        header_font = Font(name='微软雅黑', size=11, bold=True)
        normal_font = Font(name='微软雅黑', size=10)
        
        # 标题
        ws.merge_cells('A1:D1')
        ws['A1'] = 'YOLO实时上课人数统计报告'
        ws['A1'].font = title_font
        ws['A1'].alignment = Alignment(horizontal='center')
        
        # 基本信息
        row = 3
        ws[f'A{row}'] = '报告生成时间:'
        ws[f'B{row}'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        row += 1
        ws[f'A{row}'] = '开始时间:'
        ws[f'B{row}'] = self.session_stats['start_time'] or 'N/A'
        row += 1
        ws[f'A{row}'] = '结束时间:'
        ws[f'B{row}'] = self.session_stats['end_time'] or 'N/A'
        row += 1
        ws[f'A{row}'] = '持续时间:'
        ws[f'B{row}'] = f"{self.session_stats['duration']:.2f}秒"
        
        # 统计信息表头
        row += 2
        headers = ['指标', '数值']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = header_font
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.font = Font(name='微软雅黑', size=10, color="FFFFFF", bold=True)
        
        # 统计数据
        stats_data = [
            ['最大人数', self.session_stats['max_count']],
            ['最小人数', self.session_stats['min_count'] if self.session_stats['min_count'] != float('inf') else 0],
            ['平均人数', round(self.session_stats['average_count'], 2)],
            ['总帧数', self.session_stats['total_frames']]
        ]
        
        for stat in stats_data:
            row += 1
            for col, value in enumerate(stat, 1):
                ws.cell(row=row, column=col, value=value)
        
        # 详细数据
        if self.session_stats['count_history']:
            row += 2
            ws.cell(row=row, column=1, value="详细记录").font = header_font
            
            row += 1
            ws.cell(row=row, column=1, value="时间戳").font = header_font
            ws.cell(row=row, column=2, value="人数").font = header_font
            
            for record in self.session_stats['count_history']:
                row += 1
                ws.cell(row=row, column=1, value=record['timestamp'])
                ws.cell(row=row, column=2, value=record['count'])
        
        # 调整列宽
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 30
        
        # 保存文件
        wb.save(filepath)
        
        if self.log_manager:
            self.log_manager.info(f"Excel报告已导出: {filepath}")
        
        return jsonify({
            'status': 'success',
            'filename': filename,
            'filepath': filepath
        })
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """
        运行Web服务器
        
        Args:
            host: 主机地址
            port: 端口号
            debug: 调试模式
        """
        print("\n" + "=" * 60)
        print("Web服务启动")
        print("=" * 60)
        print(f"访问地址: http://localhost:{port}")
        print(f"本地访问: http://127.0.0.1:{port}")
        print("=" * 60)
        print("按 Ctrl+C 停止服务\n")
        
        self.app.run(host=host, port=port, debug=debug)


# 导入numpy
import numpy as np
