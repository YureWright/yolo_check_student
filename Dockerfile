# 使用Python官方镜像作为基础镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive

# 安装系统依赖（OpenCV、OpenSSL等）
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    openssl \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装Python包
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p model face_lib/faces logs sign_records/photos sign_records/sheets qrcodes temp_faces roll_call_images

# 下载YOLO模型（可选，如果model目录为空）
RUN if [ ! -f "model/yolov8s.pt" ]; then \
        echo "Warning: YOLO model not found. Please mount model directory or download manually."; \
    fi

# 暴露端口
EXPOSE 5000 8888

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

# 启动命令（默认启动Web服务）
CMD ["python", "web_app.py"]
