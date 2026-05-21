"""
课堂随机点名模块
负责从检测到的人体中随机选择一个进行点名
"""

import cv2
import random
import os
from datetime import datetime


class RollCallManager:
    """课堂随机点名管理器"""
    
    def __init__(self, save_dir='roll_call_images'):
        """
        初始化点名管理器
        
        Args:
            save_dir: 点名图片保存目录
        """
        self.save_dir = save_dir
        self.current_image_path = None
        
        # 创建保存目录
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
    
    def select_random_person(self, frame, boxes, confidences):
        """
        从检测到的人体中随机选择一个人进行点名
        
        Args:
            frame: 当前视频帧
            boxes: 检测到的边界框列表 [[x1, y1, x2, y2], ...]
            confidences: 置信度列表
            
        Returns:
            dict: 包含点名结果的字典
                - success: 是否成功
                - image_path: 截图路径
                - person_index: 选中的人员索引
                - box: 选中的边界框
                - confidence: 置信度
                - message: 提示信息
        """
        if not boxes or len(boxes) == 0:
            return {
                'success': False,
                'message': '未检测到人员，无法点名'
            }
        
        # 随机选择一个人
        person_index = random.randint(0, len(boxes) - 1)
        selected_box = boxes[person_index]
        selected_confidence = confidences[person_index]
        
        # 截取该人员的图像
        x1, y1, x2, y2 = selected_box
        
        # 确保坐标在有效范围内
        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        
        # 截取图像
        person_image = frame[y1:y2, x1:x2]
        
        if person_image.size == 0:
            return {
                'success': False,
                'message': '截图失败，请重试'
            }
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"roll_{timestamp}.jpg"
        filepath = os.path.join(self.save_dir, filename)
        
        # 保存截图
        try:
            cv2.imwrite(filepath, person_image)
            self.current_image_path = filepath
            
            return {
                'success': True,
                'image_path': filepath,  # 返回完整路径
                'person_index': person_index,
                'box': selected_box,
                'confidence': selected_confidence,
                'message': f'已随机选择第 {person_index + 1} 位同学'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'保存图片失败: {str(e)}'
            }
    
    def get_current_image(self):
        """
        获取当前点名图片
        
        Returns:
            str: 图片路径，如果没有则返回None
        """
        return self.current_image_path
    
    def clear_cache(self):
        """清除缓存的点名图片"""
        if self.current_image_path and os.path.exists(self.current_image_path):
            try:
                os.remove(self.current_image_path)
                self.current_image_path = None
                return True
            except:
                return False
        return False
    
    def cleanup_old_images(self, days_to_keep=7):
        """
        清理旧的点名图片
        
        Args:
            days_to_keep: 保留最近多少天的图片
        """
        import time
        
        try:
            current_time = time.time()
            for filename in os.listdir(self.save_dir):
                if filename.startswith('roll_') and filename.endswith('.jpg'):
                    filepath = os.path.join(self.save_dir, filename)
                    file_age = current_time - os.path.getmtime(filepath)
                    
                    # 删除超过指定天数的图片
                    if file_age > days_to_keep * 86400:
                        os.remove(filepath)
        except Exception as e:
            print(f"清理旧图片失败: {str(e)}")
    
    def draw_selected_box(self, frame, box, color=(0, 0, 255), thickness=3):
        """
        在帧上绘制选中人员的边框（红色突出显示）
        
        Args:
            frame: 视频帧
            box: 边界框 [x1, y1, x2, y2]
            color: 边框颜色 (B, G, R)
            thickness: 线条粗细
            
        Returns:
            绘制后的帧
        """
        x1, y1, x2, y2 = box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
        
        # 添加标签
        label = "SELECTED"
        cv2.putText(frame, label, (x1, y1 - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        return frame
