"""
配置文件示例
复制此文件为 config.py 并根据实际需求修改配置参数
"""

# ==================== 摄像头配置 ====================

# 摄像头索引（0表示默认摄像头，多摄像头时可尝试1,2...）
CAMERA_INDEX = 0

# 视频帧宽度（像素）
FRAME_WIDTH = 640

# 视频帧高度（像素）
FRAME_HEIGHT = 480

# ==================== 模型配置 ====================

# YOLO模型路径
MODEL_PATH = 'model/yolov8s.pt'

# 检测置信度阈值（0-1之间，越高越严格）
CONFIDENCE_THRESHOLD = 0.5

# ==================== 显示配置 ====================

# 是否显示检测框
SHOW_BOXES = True

# 是否显示置信度
SHOW_CONFIDENCE = True

# 是否显示统计信息
SHOW_STATS = True

# 文本颜色 (B, G, R) - OpenCV使用BGR格式
TEXT_COLOR = (0, 255, 255)  # 黄色

# 检测框颜色 (B, G, R)
BOX_COLOR = (0, 255, 0)  # 绿色

# ==================== 统计配置 ====================

# 是否启用异常检测
ENABLE_ANOMALY_DETECTION = True

# 最小人数阈值（低于此值触发警告）
MIN_PEOPLE_THRESHOLD = 10

# 最大人数阈值（高于此值触发警告）
MAX_PEOPLE_THRESHOLD = 50

# 历史记录保留数量 
HISTORY_SIZE = 100

# ==================== 性能配置 ====================

# 是否跳帧检测（True表示每隔一帧检测一次，提高性能）
SKIP_FRAMES = False

# 跳帧间隔（仅在SKIP_FRAMES=True时有效）
SKIP_INTERVAL = 2

# ==================== 保存配置 ====================

# 是否保存检测结果视频
SAVE_VIDEO = False

# 输出视频文件路径
OUTPUT_FILE = 'output.avi'

# 输出视频帧率
OUTPUT_FPS = 30

# ==================== 其他配置 ====================

# 控制台日志级别（DEBUG/INFO/WARNING/ERROR）
LOG_LEVEL = 'INFO'

# 是否显示详细日志
VERBOSE = False
