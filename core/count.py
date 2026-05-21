"""
人数统计模块
负责统计和记录检测到的人数信息
"""

import time
from datetime import datetime


class PeopleCounter:
    """人数统计器类"""
    
    def __init__(self):
        """初始化人数统计器"""
        self.current_count = 0  # 当前人数
        self.max_count = 0      # 最大人数
        self.min_count = float('inf')  # 最小人数
        self.total_frames = 0   # 总帧数
        self.count_history = []  # 人数历史记录
        self.start_time = time.time()  # 开始时间
    
    def update_count(self, count):
        """
        更新人数统计
        
        Args:
            count: 当前检测到的人数
        """
        self.current_count = count
        self.total_frames += 1
        
        # 更新最大值和最小值
        if count > self.max_count:
            self.max_count = count
        
        if count < self.min_count:
            self.min_count = count
        
        # 记录历史数据（带时间戳）
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.count_history.append({
            'timestamp': timestamp,
            'count': count
        })
        
        # 保持历史记录在合理范围内（最近100条）
        if len(self.count_history) > 100:
            self.count_history = self.count_history[-100:]
    
    def get_statistics(self):
        """
        获取统计信息
        
        Returns:
            dict: 包含各种统计信息的字典
        """
        elapsed_time = time.time() - self.start_time
        
        stats = {
            'current_count': self.current_count,
            'max_count': self.max_count if self.max_count != 0 else 0,
            'min_count': self.min_count if self.min_count != float('inf') else 0,
            'average_count': self.get_average_count(),
            'total_frames': self.total_frames,
            'elapsed_time': f"{elapsed_time:.2f}秒",
            'fps': self.total_frames / elapsed_time if elapsed_time > 0 else 0
        }
        
        return stats
    
    def get_average_count(self):
        """
        计算平均人数
        
        Returns:
            float: 平均人数
        """
        if not self.count_history:
            return 0
        
        total = sum(record['count'] for record in self.count_history)
        return total / len(self.count_history)
    
    def reset(self):
        """重置统计信息"""
        self.current_count = 0
        self.max_count = 0
        self.min_count = float('inf')
        self.total_frames = 0
        self.count_history = []
        self.start_time = time.time()
    
    def get_anomaly_alert(self, min_threshold=None, max_threshold=None):
        """
        检测异常情况（人数异常）
        
        Args:
            min_threshold: 最小人数阈值（可选）
            max_threshold: 最大人数阈值（可选）
            
        Returns:
            str: 异常提示信息，如果没有异常则返回空字符串
        """
        alert = ""
        
        if min_threshold is not None and self.current_count < min_threshold:
            alert = f"⚠️  警告：人数过少 ({self.current_count}人)"
        
        if max_threshold is not None and self.current_count > max_threshold:
            alert = f"⚠️  警告：人数过多 ({self.current_count}人)"
        
        return alert
    
    def format_display_text(self):
        """
        格式化显示文本
        
        Returns:
            list: 包含多行显示文本的列表
        """
        stats = self.get_statistics()
        
        display_lines = [
            f"当前人数: {stats['current_count']}",
            f"最大人数: {stats['max_count']}",
            f"最小人数: {stats['min_count']}",
            f"平均人数: {stats['average_count']:.1f}",
            f"FPS: {stats['fps']:.1f}"
        ]
        
        return display_lines
