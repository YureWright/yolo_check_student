# 模型目录使用说明

## 存放内容

请将YOLO预训练模型文件放在此目录下。

## 推荐模型

### YOLOv8系列（推荐）
- **yolov8n.pt** - 最小最快，适合实时检测
- **yolov8s.pt** - 平衡速度和精度（⭐推荐）
- **yolov8m.pt** - 中等大小，更高精度
- **yolov8l.pt** - 较大，最高精度

### YOLOv5系列
- **yolov5s.pt** - 小型模型
- **yolov5m.pt** - 中型模型

## 下载地址

### YOLOv8模型
GitHub官方发布：
https://github.com/ultralytics/assets/releases

或直接下载yolov8s.pt：
https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt

## 使用方法

1. 下载模型文件
2. 将 `.pt` 文件放入此目录
3. 确保 `main.py` 中的 `MODEL_PATH` 指向正确的模型文件

## 注意事项

- 首次使用需要下载模型文件（约20MB）
- 模型文件较大，建议单独下载
- 可以使用不同的模型文件进行性能对比测试
