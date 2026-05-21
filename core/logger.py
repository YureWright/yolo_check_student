"""
日志管理模块
负责程序运行日志的记录和管理
"""

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler


class LogManager:
    """日志管理器类"""
    
    # 日志目录
    LOG_DIR = 'logs'
    
    def __init__(self, log_name='yolo_class_count', log_level=logging.INFO):
        """
        初始化日志管理器
        
        Args:
            log_name: 日志文件名称前缀
            log_level: 日志级别
        """
        self.log_name = log_name
        self.log_level = log_level
        self.logger = None
        self.log_file = None
        
        # 创建日志目录
        self._create_log_directory()
        
        # 初始化日志器
        self._setup_logger()
    
    def _create_log_directory(self):
        """创建日志目录"""
        if not os.path.exists(self.LOG_DIR):
            os.makedirs(self.LOG_DIR)
            print(f"✓ 日志目录已创建: {self.LOG_DIR}")
    
    def _setup_logger(self):
        """配置日志器"""
        # 生成日志文件名（包含时间戳）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = os.path.join(self.LOG_DIR, f"{self.log_name}_{timestamp}.log")
        
        # 创建日志器
        self.logger = logging.getLogger(f"{self.log_name}_{timestamp}")
        self.logger.setLevel(self.log_level)
        
        # 避免重复添加handler
        if self.logger.handlers:
            self.logger.handlers.clear()
        
        # 创建文件处理器（轮转日志，最大10MB，保留5个备份）
        file_handler = RotatingFileHandler(
            self.log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(self.log_level)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(self.log_level)
        
        # 创建格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器到日志器
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def get_logger(self):
        """
        获取日志器实例
        
        Returns:
            logging.Logger: 日志器实例
        """
        return self.logger
    
    def info(self, message):
        """记录INFO级别日志"""
        if self.logger:
            self.logger.info(message)
    
    def warning(self, message):
        """记录WARNING级别日志"""
        if self.logger:
            self.logger.warning(message)
    
    def error(self, message):
        """记录ERROR级别日志"""
        if self.logger:
            self.logger.error(message)
    
    def debug(self, message):
        """记录DEBUG级别日志"""
        if self.logger:
            self.logger.debug(message)
    
    def critical(self, message):
        """记录CRITICAL级别日志"""
        if self.logger:
            self.logger.critical(message)
    
    def get_log_file_path(self):
        """
        获取当前日志文件路径
        
        Returns:
            str: 日志文件路径
        """
        return self.log_file
    
    def log_system_info(self):
        """记录系统环境信息"""
        import platform
        import sys
        
        try:
            self.info("=" * 60)
            self.info("系统环境信息")
            self.info("=" * 60)
            self.info(f"操作系统: {platform.system()} {platform.release()}")
            self.info(f"Python版本: {sys.version}")
            self.info(f"架构: {platform.architecture()}")
            self.info(f"处理器: {platform.processor()}")
            self.info("=" * 60)
        except Exception as e:
            self.error(f"记录系统信息失败: {str(e)}")
    
    def log_execution_start(self):
        """记录程序启动信息"""
        self.info("=" * 60)
        self.info("程序启动")
        self.info(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.info("=" * 60)
        self.log_system_info()
    
    def log_execution_end(self, duration=0):
        """记录程序结束信息"""
        self.info("=" * 60)
        self.info("程序结束")
        self.info(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.info(f"运行时长: {duration:.2f}秒")
        self.info("=" * 60)
    
    def log_exception(self, exception, context=""):
        """
        记录异常信息
        
        Args:
            exception: 异常对象
            context: 异常上下文描述
        """
        import traceback
        
        self.error("=" * 60)
        self.error(f"发生异常: {context}")
        self.error(f"异常类型: {type(exception).__name__}")
        self.error(f"异常信息: {str(exception)}")
        self.error(f"堆栈跟踪:\n{traceback.format_exc()}")
        self.error("=" * 60)
    
    def cleanup_old_logs(self, days_to_keep=30):
        """
        清理旧日志文件
        
        Args:
            days_to_keep: 保留最近多少天的日志
        """
        import time
        
        try:
            current_time = time.time()
            for filename in os.listdir(self.LOG_DIR):
                if filename.endswith('.log'):
                    filepath = os.path.join(self.LOG_DIR, filename)
                    file_age = current_time - os.path.getmtime(filepath)
                    
                    # 删除超过指定天数的日志文件
                    if file_age > days_to_keep * 86400:  # 转换为秒
                        os.remove(filepath)
                        self.info(f"已删除旧日志文件: {filename}")
        except Exception as e:
            self.error(f"清理旧日志失败: {str(e)}")
