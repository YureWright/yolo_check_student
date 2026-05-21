"""
工具函数模块
提供通用的工具函数支持
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import time


def create_video_writer(output_file='output.avi', fps=30, frame_size=(640, 480)):
    """
    创建视频写入器（用于保存检测结果）
    
    Args:
        output_file: 输出文件路径
        fps: 帧率
        frame_size: 帧尺寸
        
    Returns:
        VideoWriter对象
    """
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    writer = cv2.VideoWriter(output_file, fourcc, fps, frame_size)
    return writer


def resize_frame(frame, width=640, height=480):
    """
    调整图像帧尺寸
    
    Args:
        frame: 原始图像帧
        width: 目标宽度
        height: 目标高度
        
    Returns:
        调整后的图像帧
    """
    resized_frame = cv2.resize(frame, (width, height))
    return resized_frame


def draw_chinese_text(frame, text, position=(10, 30), font_size=24, color=(255, 255, 255)):
    """
    在OpenCV图像上绘制中文文本（使用PIL）
    
    Args:
        frame: OpenCV图像帧（BGR格式）
        text: 要绘制的中文文本
        position: 起始位置 (x, y)
        font_size: 字体大小
        color: 字体颜色 (R, G, B)
        
    Returns:
        绘制了中文的图像帧
    """
    # 将OpenCV的BGR转换为RGB
    img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    # 转换为PIL图像
    pil_img = Image.fromarray(img_rgb)
    # 创建绘图对象
    draw = ImageDraw.Draw(pil_img)
    
    # 尝试使用系统字体
    try:
        # Windows系统字体
        font = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", font_size)
    except:
        try:
            # macOS系统字体
            font = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", font_size)
        except:
            try:
                # Linux系统字体
                font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", font_size)
            except:
                # 使用默认字体
                font = ImageFont.load_default()
    
    # 绘制文本
    draw.text(position, text, font=font, fill=color)
    
    # 转换回OpenCV格式
    img_array = np.array(pil_img)
    frame_with_text = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    
    return frame_with_text


def draw_text_multiline(frame, text_lines, position=(10, 30), 
                        font_scale=0.7, color=(255, 255, 255), thickness=2):
    """
    在图像上绘制多行文本（支持中文）
    
    Args:
        frame: OpenCV图像帧
        text_lines: 文本行列表
        position: 起始位置 (x, y)
        font_scale: 字体大小
        color: 字体颜色 (B, G, R)
        thickness: 字体粗细
        
    Returns:
        绘制了文本的图像帧
    """
    x, y = position
    line_height = int(30 * font_scale)
    
    # 检查是否包含中文字符
    has_chinese = any('\u4e00' <= char <= '\u9fff' for line in text_lines for char in line)
    
    if has_chinese:
        # 如果包含中文，使用PIL绘制
        for i, line in enumerate(text_lines):
            y_pos = y + i * line_height
            frame = draw_chinese_text(frame, line, (x, y_pos), 
                                     font_size=int(font_scale * 20), 
                                     color=(color[2], color[1], color[0]))  # BGR转RGB
    else:
        # 纯英文使用OpenCV原生绘制
        for i, line in enumerate(text_lines):
            y_pos = y + i * line_height
            cv2.putText(frame, line, (x, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness)
    
    return frame


def check_camera_available(camera_index=0):
    """
    检查摄像头是否可用
    
    Args:
        camera_index: 摄像头索引
        
    Returns:
        bool: 摄像头是否可用
    """
    cap = cv2.VideoCapture(camera_index)
    if cap.isOpened():
        ret, frame = cap.read()
        cap.release()
        return ret
    else:
        return False


def get_camera_info(camera_index=0):
    """
    获取摄像头信息
    
    Args:
        camera_index: 摄像头索引
        
    Returns:
        dict: 包含摄像头信息的字典
    """
    cap = cv2.VideoCapture(camera_index)
    info = {
        'available': False,
        'width': 0,
        'height': 0,
        'fps': 0
    }
    
    if cap.isOpened():
        info['available'] = True
        info['width'] = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        info['height'] = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        info['fps'] = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
    
    return info


class FPSCounter:
    """FPS计数器类"""
    
    def __init__(self):
        """初始化FPS计数器"""
        self.prev_time = 0
        self.fps = 0
    
    def update(self):
        """
        更新FPS值
        
        Returns:
            float: 当前FPS值
        """
        current_time = time.time()
        delta_time = current_time - self.prev_time
        
        if delta_time > 0:
            self.fps = 1.0 / delta_time
        
        self.prev_time = current_time
        return self.fps
    
    def get_fps(self):
        """
        获取当前FPS值
        
        Returns:
            float: FPS值
        """
        return self.fps


