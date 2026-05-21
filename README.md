# YOLO实时上课人数统计与智能考勤系统

## 📋 项目简介

基于YOLO预训练模型的实时课堂管理系统，支持**桌面版**和**Web版**两种运行模式。集成了人体检测、人脸识别、随机点名、签到表生成等完整功能，适用于现代化智慧教室场景。

## ✨ 核心功能

### 🎯 基础功能（v1.0）
- ✅ 摄像头实时视频采集
- ✅ YOLOv8高精度人体检测
- ✅ 实时人数统计与显示
- ✅ FPS实时显示
- ✅ 异常人数提示（可配置）
- ✅ 统计数据重置功能

### 🌐 Web界面（v1.2）
- 🌐 **现代化网页前端** - 渐变紫色主题，流畅动画效果
- 📊 **数据报告导出** - 支持JSON和Excel格式报告导出
- 📝 **完整日志系统** - 自动记录运行信息，便于问题排查
- 🔤 **中文显示优化** - 完美支持中英文混合显示
- 🎨 **高级UI设计** - 流动感强的现代化界面设计

### 👤 智能识别（v1.3）
- 🎲 **课堂随机点名** - 智能随机抽取学生，自动截图展示
- 👤 **人脸识别匹配** - 本地人脸库管理，实时身份识别
- 📁 **模块化扩展** - 完全独立的新功能，不影响原有代码

### 📱 移动互联（v1.4 - 最新版本）
- 📱 **二维码手机摄像头** - 扫码即可使用手机摄像头，多设备灵活取景（待实现）
- 📊 **一键签到表生成** - 自动统计考勤，现场照片留档，Excel/CSV双格式导出
- 👤 **人脸批量导入** - 智能提取未匹配人脸，支持新建档案和补充样本

## 🚀 快速开始

### 环境要求
- Python 3.8+
- 摄像头设备
- Windows/macOS/Linux

### 安装步骤

#### 1. 克隆或下载项目

```bash
cd yolo_class_count
```

#### 2. 安装依赖

```bash
pip install -r requirements.txt
```

或使用国内镜像加速：

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

#### 3. 下载YOLO模型

下载YOLOv8预训练模型并放入 `model/` 目录：

**下载地址**：
- yolov8s.pt (推荐): https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt
- yolov8n.pt (更快): https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt

#### 4. （可选）安装OpenSSL

如需使用HTTPS手机摄像头功能，需要安装OpenSSL：

**Windows用户**：
- 从 https://slproweb.com/products/Win32OpenSSL.html 下载
- 或Conda用户：`conda install openssl`

**macOS用户**：
```bash
brew install openssl
```

**Linux用户**：
```bash
sudo apt-get install openssl
```

### 启动应用

#### 方式一：桌面版（传统模式）

**Windows用户**：双击 `start.bat`

**命令行启动**：
```bash
python main.py
```

**使用说明**：
- 📹 应用启动后会自动打开摄像头
- 👁️ 实时显示检测框和人数统计信息
- ⌨️ **按 'q' 键**：退出应用
- 🔄 **按 'r' 键**：重置统计数据

---

#### 方式二：Web版（推荐）

**Windows用户**：双击 `start_web.bat`

**命令行启动**：
```bash
python web_app.py
```

**访问网页**：在浏览器中打开 http://localhost:5000

**操作流程**：
1. 点击【▶ 开始检测】启动摄像头
2. 查看实时画面和统计数据
3. 使用右侧功能按钮（人脸识别、随机点名等）
4. 点击【📊 导出报告】导出数据
5. 点击【⏹ 停止检测】结束

---

#### 方式三：Docker部署（推荐生产环境）

#### 前置要求
- Docker Desktop 20.10+
- Docker Compose 2.0+

#### 快速启动

**Windows用户**：双击 `docker-start.bat`

**命令行启动**：
```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f
```

#### 访问应用
- Web界面：http://localhost:5000
- 手机摄像头端口：8888

#### 停止服务
```bash
docker-compose down
```

详细Docker部署指南请查看：**[Docker部署指南.md](Docker部署指南.md)**

---

## 📖 功能详细说明

详细的功能说明和使用方法请查看：**[功能说明与使用方法.md](功能说明与使用方法.md)**

包含以下内容：
- 各版本功能详细介绍
- 人脸识别配置指南
- 随机点名使用教程
- 手机摄像头连接步骤
- 签到表生成流程
- 人脸批量导入操作
- 常见问题解答

## 📝 更新日志

完整的版本更新历史请查看：**[更新日志.md](更新日志.md)**

包含：
- 每个版本的详细变更记录
- 新增功能列表
- 技术改进说明
- Bug修复记录
- 升级指南

## ⚙️ 配置说明

### 修改检测参数

编辑 `web_app.py` 或 `main.py`：

```python
CAMERA_INDEX = 0              # 摄像头索引
MODEL_PATH = 'model/yolov8s.pt'  # YOLO模型路径
CONFIDENCE_THRESHOLD = 0.5    # 置信度阈值（0-1之间）
FRAME_WIDTH = 640             # 帧宽度
FRAME_HEIGHT = 480            # 帧高度
```

### 调整报警阈值

```python
anomaly_alert = counter.get_anomaly_alert(min_threshold=1, max_threshold=50)
```

## 🗂️ 项目结构

```
yolo_class_count/
├── core/                  # 核心模块
│   ├── detect.py         # YOLO检测引擎
│   ├── count.py          # 人数统计器
│   ├── face_recognize.py # 人脸识别模块
│   ├── roll_call.py      # 随机点名模块
│   ├── qrcode_camera.py  # 手机摄像头模块
│   ├── sign_sheet.py     # 签到表生成模块
│   ├── face_import.py    # 人脸批量导入模块
│   ├── web_server.py     # Web服务器
│   └── logger.py         # 日志系统
├── frontend/             # 前端界面
│   └── templates/
│       └── index.html    # 主页面
├── model/                # YOLO模型文件
├── face_lib/            # 人脸数据库
├── logs/                # 运行日志
├── sign_records/        # 签到记录
├── qrcodes/            # 二维码图片
├── temp_faces/         # 临时人脸图片
├── web_app.py          # Web版主程序
├── main.py             # 桌面版主程序
├── requirements.txt    # 依赖清单
├── README.md           # 项目说明（本文件）
├── 功能说明与使用方法.md  # 详细功能文档
└── 更新日志.md          # 版本历史记录
```

## 🛠️ 技术栈

- **深度学习**：Ultralytics YOLOv8
- **计算机视觉**：OpenCV + opencv-contrib-python
- **Web框架**：Flask
- **数据处理**：NumPy, Pandas, openpyxl
- **图像处理**：Pillow, qrcode
- **前端技术**：HTML5 + CSS3 + JavaScript

## ❓ 常见问题

### Q1: 人脸识别功能无法使用？

**解决方案**：
1. 确保安装了`opencv-contrib-python`
2. 运行修复脚本：`fix_face_recognition.bat`
3. 查看详细指南：[功能说明与使用方法.md](功能说明与使用方法.md)

### Q2: 手机摄像头无法连接？

**解决方案**：
1. 确保电脑和手机在同一网络（推荐热点直连）
2. 首次访问需在浏览器中信任自签名证书
3. 使用Chrome或Safari浏览器
4. 详见：[功能说明与使用方法.md](功能说明与使用方法.md) - 手机摄像头章节

### Q3: 签到表生成失败？

**解决方案**：
1. 确保已启动检测并有人脸识别结果
2. 检查是否有写入权限
3. 查看详细错误日志

更多问题请查看 **[功能说明与使用方法.md](功能说明与使用方法.md)** 的FAQ章节

## 📄 许可证

本项目仅供学习和研究使用。

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📞 联系方式

如有问题或建议，请提交Issue。
2023200449@ruc.edu.cn

---

**祝使用愉快！** 🎓📊

**最新版本**：v1.4.0 (2024-01-25)
