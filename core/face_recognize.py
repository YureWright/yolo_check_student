"""
人脸识别身份匹配模块
负责本地人脸库管理和身份匹配
"""

import cv2
import os
import json
import numpy as np
from datetime import datetime


class FaceDatabase:
    """本地人脸数据库管理类"""
    
    def __init__(self, db_dir='face_lib'):
        """
        初始化人脸数据库
        
        Args:
            db_dir: 人脸库根目录
        """
        self.db_dir = db_dir
        self.faces_dir = os.path.join(db_dir, 'faces')
        self.info_file = os.path.join(db_dir, 'face_info.json')
        
        # 人脸特征缓存（实际项目中应使用专业的人脸识别库）
        self.face_cache = {}
        
        # 创建目录
        if not os.path.exists(self.faces_dir):
            os.makedirs(self.faces_dir)
        
        # 加载人脸信息
        self.face_info = self._load_face_info()
    
    def _load_face_info(self):
        """
        加载人脸身份信息
        
        Returns:
            dict: 人脸信息字典 {face_id: {name, student_id, ...}}
        """
        if os.path.exists(self.info_file):
            try:
                with open(self.info_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_face_info(self):
        """保存人脸信息到文件"""
        try:
            with open(self.info_file, 'w', encoding='utf-8') as f:
                json.dump(self.face_info, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存人脸信息失败: {str(e)}")
            return False
    
    def add_face(self, face_image, name, student_id, extra_info=None):
        """
        添加新的人脸到数据库
        
        Args:
            face_image: 人脸图像（numpy数组）
            name: 姓名
            student_id: 学号
            extra_info: 额外信息（可选）
            
        Returns:
            dict: 添加结果
        """
        # 生成唯一ID
        face_id = f"face_{len(self.face_info) + 1:04d}"
        
        # 保存人脸图片
        filename = f"{face_id}.jpg"
        filepath = os.path.join(self.faces_dir, filename)
        cv2.imwrite(filepath, face_image)
        
        # 记录信息
        self.face_info[face_id] = {
            'name': name,
            'student_id': student_id,
            'filename': filename,
            'added_time': datetime.now().isoformat(),
            'extra_info': extra_info or {}
        }
        
        # 保存到文件
        self.save_face_info()
        
        return {
            'success': True,
            'face_id': face_id,
            'message': f'成功添加 {name} ({student_id})'
        }
    
    def get_all_faces(self):
        """获取所有人脸信息"""
        return self.face_info
    
    def remove_face(self, face_id):
        """
        删除指定人脸
        
        Args:
            face_id: 人脸ID
            
        Returns:
            bool: 是否删除成功
        """
        if face_id in self.face_info:
            # 删除图片文件
            filename = self.face_info[face_id]['filename']
            filepath = os.path.join(self.faces_dir, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
            
            # 删除信息
            del self.face_info[face_id]
            self.save_face_info()
            return True
        return False
    
    def update_face_info(self, face_id, new_info):
        """
        更新人脸信息
        
        Args:
            face_id: 人脸ID
            new_info: 新的信息字典
            
        Returns:
            bool: 是否更新成功
        """
        if face_id in self.face_info:
            self.face_info[face_id].update(new_info)
            self.save_face_info()
            return True
        return False


class FaceRecognizer:
    """人脸识别器"""
    
    def __init__(self, face_db=None):
        """
        初始化人脸识别器
        
        Args:
            face_db: FaceDatabase实例，如果为None则自动创建
        """
        self.face_db = face_db or FaceDatabase()
        
        # 尝试加载OpenCV的人脸识别器（简化版）
        try:
            # 使用LBPH人脸识别器
            self.recognizer = cv2.face.LBPHFaceRecognizer_create()
            self.is_trained = False
            self.labels_map = {}  # label -> face_id映射
            self.face_labels = []  # 训练用标签列表
        except:
            self.recognizer = None
            self.is_trained = False
            print("警告：OpenCV contrib模块未安装，将使用简化的人脸比对")
    
    def train_from_database(self):
        """
        从人脸数据库训练识别器
        
        Returns:
            dict: 训练结果
        """
        if self.recognizer is None:
            return {
                'success': False,
                'message': '人脸识别器不可用'
            }
        
        faces_dir = self.face_db.faces_dir
        face_info = self.face_db.get_all_faces()
        
        if not face_info:
            return {
                'success': False,
                'message': '人脸库为空，请先添加人脸'
            }
        
        faces = []
        labels = []
        label_to_id = {}
        current_label = 0
        
        for face_id, info in face_info.items():
            # 获取所有样本文件（包括主图片和补充样本）
            sample_files = info.get('samples', [info['filename']])
            
            for filename in sample_files:
                filepath = os.path.join(faces_dir, filename)
                
                if os.path.exists(filepath):
                    # 读取并转换为灰度图
                    img = cv2.imread(filepath, cv2.IMREAD_GRAYSCALE)
                    if img is not None:
                        # 调整大小
                        img = cv2.resize(img, (100, 100))
                        faces.append(img)
                        labels.append(current_label)
                        label_to_id[current_label] = face_id
            
            # 每个face_id分配一个唯一的label
            current_label += 1
        
        if len(faces) == 0:
            return {
                'success': False,
                'message': '没有有效的人脸图片'
            }
        
        # 训练识别器
        try:
            self.recognizer.train(faces, np.array(labels))
            self.labels_map = label_to_id
            self.is_trained = True
            
            return {
                'success': True,
                'message': f'训练完成，共{len(faces)}个人脸',
                'face_count': int(len(faces))  # 确保是Python int
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'训练失败: {str(e)}'
            }
    
    def recognize_face(self, face_image):
        """
        识别单个人脸
        
        Args:
            face_image: 人脸图像（BGR格式）
            
        Returns:
            dict: 识别结果
                - success: 是否成功
                - matched: 是否匹配成功
                - face_id: 匹配的人脸ID
                - name: 姓名
                - student_id: 学号
                - confidence: 置信度
                - message: 提示信息
        """
        if not self.is_trained or self.recognizer is None:
            return {
                'success': False,
                'matched': False,
                'message': '识别器未训练，请先调用train_from_database()'
            }
        
        try:
            # 转换为灰度图
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            # 调整大小
            gray = cv2.resize(gray, (100, 100))
            
            # 预测
            label, confidence = self.recognizer.predict(gray)
            
            # 置信度阈值（越小越相似，通常<50认为匹配）
            threshold = 120
            
            if confidence < threshold and label in self.labels_map:
                face_id = self.labels_map[label]
                info = self.face_db.face_info.get(face_id, {})
                
                return {
                    'success': True,
                    'matched': True,
                    'face_id': face_id,
                    'name': info.get('name', '未知'),
                    'student_id': info.get('student_id', '未知'),
                    'confidence': float(confidence),  # 转换为Python float
                    'message': f'识别成功: {info.get("name", "未知")} ({info.get("student_id", "未知")})'
                }
            else:
                return {
                    'success': True,
                    'matched': False,
                    'message': f'未匹配到已知人员 (置信度: {float(confidence):.2f})'  # 转换为Python float
                }
        
        except Exception as e:
            return {
                'success': False,
                'matched': False,
                'message': f'识别失败: {str(e)}'
            }
    
    def detect_and_recognize(self, frame, face_cascade=None):
        """
        检测并识别人脸
        
        Args:
            frame: 视频帧
            face_cascade: OpenCV人脸检测器（可选，默认使用内置）
            
        Returns:
            list: 识别结果列表
        """
        if face_cascade is None:
            # 使用预训练的人脸检测器
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            face_cascade = cv2.CascadeClassifier(cascade_path)
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 直方图均衡化，提高检测率
        gray = cv2.equalizeHist(gray)
        
        # 检测人脸 - 调整参数以提高检测率
        # scaleFactor: 图像缩放比例，1.1更精细但更慢
        # minNeighbors: 每个候选矩形至少保留的邻居数，3比5更容易检测到
        # minSize: 最小人脸尺寸，避免检测到太小的区域
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,      # 从1.3改为1.1，更精细
            minNeighbors=3,       # 从5改为3，降低阈值
            minSize=(30, 30),     # 最小人脸尺寸
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        print(f"[DEBUG] 检测到 {len(faces)} 个人脸")
        
        results = []
        for (x, y, w, h) in faces:
            # 确保人脸区域有效
            if w < 20 or h < 20:
                continue
            
            # 截取人脸区域
            face_img = frame[y:y+h, x:x+w]
            
            if face_img.size > 0:
                # 识别
                result = self.recognize_face(face_img)
                # 将NumPy int32转换为Python int，确保JSON可序列化
                result['box'] = [int(x), int(y), int(x+w), int(y+h)]
                results.append(result)
        
        return results
    
    def draw_recognition_results(self, frame, results):
        """
        在帧上绘制识别结果
        
        Args:
            frame: 视频帧
            results: 识别结果列表
            
        Returns:
            绘制后的帧
        """
        for result in results:
            if 'box' in result:
                x1, y1, x2, y2 = result['box']
                
                # 根据匹配结果选择颜色
                color = (0, 255, 0) if result.get('matched') else (0, 0, 255)
                
                # 绘制边框
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                
                # 准备标签文本
                if result.get('matched'):
                    label = f"{result.get('name', '?')} ({result.get('student_id', '?')})"
                else:
                    label = "Unknown"
                
                # 绘制标签背景
                text_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
                cv2.rectangle(frame, (x1, y1 - 25), (x1 + text_size[0], y1), color, -1)
                
                # 绘制文本
                cv2.putText(frame, label, (x1, y1 - 5), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        return frame
