# 前端扩展目录

## 说明

此目录用于存放前端界面代码，可扩展以下功能：

### 可扩展功能

1. **Web管理界面**
   - 实时查看监控画面
   - 历史数据查询
   - 参数配置
   - 报表展示

2. **桌面应用界面**
   - 使用 PyQt/Tkinter 开发
   - 更友好的用户交互
   - 本地数据管理

3. **移动端应用**
   - 远程监控
   - 消息推送

## 技术栈建议

### Web端
- **后端**: Flask / FastAPI
- **前端**: Vue.js / React
- **数据库**: SQLite / MySQL
- **实时通信**: WebSocket

### 桌面端
- **PyQt5/PyQt6**: 功能强大，界面美观
- **Tkinter**: Python内置，简单易用

## 开发计划

欢迎在此目录下开发前端功能，与核心检测模块解耦。

## API接口

核心模块已准备好，可通过以下方式调用：

```python
from core.detect import YoloDetector
from core.count import PeopleCounter

# 初始化
detector = YoloDetector(model_path='model/yolov8s.pt')
counter = PeopleCounter()

# 执行检测和统计
results = detector.detect(frame)
boxes, confidences, count = detector.process_detections(results)
counter.update_count(count)
```
