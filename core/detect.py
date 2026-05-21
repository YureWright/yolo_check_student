"""
YOLO人体检测核心模块
负责加载模型、执行检测、返回检测结果
"""

import cv2
from ultralytics import YOLO
import os


class YoloDetector:
    """YOLO人体检测器类"""
    
    def __init__(self, model_path='model/yolov8s.pt', confidence_threshold=0.5):
        """
        初始化YOLO检测器
        
        Args:
            model_path: YOLO模型文件路径
            confidence_threshold: 置信度阈值，低于此值的检测结果将被过滤
        """
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.model = None
        
        # 加载模型
        self.load_model()
    
    def load_model(self):
        """加载YOLO预训练模型"""
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"模型文件不存在: {self.model_path}")
        
        try:
            self.model = YOLO(self.model_path)
            print(f"✓ 模型加载成功: {self.model_path}")
        except Exception as e:
            raise Exception(f"模型加载失败: {str(e)}")
    
    def detect(self, frame):
        """
        对单帧图像进行人体检测
        
        Args:
            frame: OpenCV图像帧（BGR格式）
            
        Returns:
            results: YOLO检测结果对象
        """
        if self.model is None:
            raise Exception("模型未加载")
        
        # 使用YOLO模型进行检测，只检测人（类别0表示person）
        results = self.model(frame, verbose=False, classes=[0])
        
        return results
    
    def process_detections(self, results):
        """
        处理检测结果，提取人体边界框和置信度
        
        Args:
            results: YOLO检测结果对象
            
        Returns:
            boxes: 边界框列表，每个元素为 [x1, y1, x2, y2]
            confidences: 置信度列表
            person_count: 检测到的人数
        """
        boxes = []
        confidences = []
        
        # 获取第一个图像的检测结果
        result = results[0]
        
        # 解析检测结果
        for box in result.boxes:
            confidence = float(box.conf[0])
            
            # 只保留置信度高于阈值的检测结果
            if confidence >= self.confidence_threshold:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                boxes.append([x1, y1, x2, y2])
                confidences.append(confidence)
        
        person_count = len(boxes)
        
        return boxes, confidences, person_count
    
    def draw_detections(self, frame, boxes, confidences):
        """
        在图像上绘制检测框和置信度
        
        Args:
            frame: OpenCV图像帧
            boxes: 边界框列表
            confidences: 置信度列表
            
        Returns:
            frame: 绘制了检测框的图像帧
        """
        for i, box in enumerate(boxes):
            x1, y1, x2, y2 = box
            confidence = confidences[i]
            
            # 绘制边界框（绿色）
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # 绘制置信度文本
            label = f"Person: {confidence:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return frame
    
    def set_confidence_threshold(self, threshold):
        """
        设置置信度阈值
        
        Args:
            threshold: 新的置信度阈值（0-1之间）
        """
        if 0 < threshold < 1:
            self.confidence_threshold = threshold
            print(f"置信度阈值已更新为: {threshold}")
        else:
            print("错误：置信度阈值必须在0到1之间")
