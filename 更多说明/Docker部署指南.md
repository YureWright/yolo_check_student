# Docker部署指南

## 📋 前置要求

- Docker Desktop 20.10+（Windows/Mac）
- Docker Engine 20.10+（Linux）
- Docker Compose 2.0+

## 🚀 快速开始

### 方式一：使用docker-compose（推荐）

#### 1. 构建镜像

```bash
docker-compose build
```

#### 2. 启动服务

```bash
docker-compose up -d
```

#### 3. 查看日志

```bash
docker-compose logs -f
```

#### 4. 访问应用

- Web界面：http://localhost:5000
- 手机摄像头端口：8888

#### 5. 停止服务

```bash
docker-compose down
```

---

### 方式二：使用docker命令

#### 1. 构建镜像

```bash
docker build -t yolo-classroom .
```

#### 2. 运行容器

**基础运行**：
```bash
docker run -d \
  --name yolo-classroom \
  -p 5000:5000 \
  -p 8888:8888 \
  yolo-classroom
```

**完整配置（推荐）**：
```bash
docker run -d \
  --name yolo-classroom \
  -p 5000:5000 \
  -p 8888:8888 \
  -v $(pwd)/model:/app/model \
  -v $(pwd)/face_lib:/app/face_lib \
  -v $(pwd)/sign_records:/app/sign_records \
  -v $(pwd)/logs:/app/logs \
  -e CAMERA_INDEX=0 \
  -e MODEL_PATH=model/yolov8s.pt \
  yolo-classroom
```

**Windows PowerShell版本**：
```powershell
docker run -d `
  --name yolo-classroom `
  -p 5000:5000 `
  -p 8888:8888 `
  -v ${PWD}/model:/app/model `
  -v ${PWD}/face_lib:/app/face_lib `
  -v ${PWD}/sign_records:/app/sign_records `
  -v ${PWD}/logs:/app/logs `
  -e CAMERA_INDEX=0 `
  -e MODEL_PATH=model/yolov8s.pt `
  yolo-classroom
```

#### 3. 查看运行状态

```bash
docker ps
docker logs -f yolo-classroom
```

#### 4. 停止和删除

```bash
docker stop yolo-classroom
docker rm yolo-classroom
```

---

## 📦 数据持久化

### 重要目录说明

| 目录 | 用途 | 是否需持久化 |
|------|------|------------|
| `model/` | YOLO模型文件 | ✅ 是（避免重复下载） |
| `face_lib/` | 人脸数据库 | ✅ 是（核心数据） |
| `sign_records/` | 签到记录 | ✅ 是（考勤档案） |
| `logs/` | 运行日志 | ⚠️ 可选 |
| `qrcodes/` | 二维码图片 | ❌ 否（临时文件） |
| `temp_faces/` | 临时人脸 | ❌ 否（临时文件） |
| `roll_call_images/` | 点名截图 | ⚠️ 可选 |

### 挂载示例

```yaml
volumes:
  # 本地目录:容器目录
  - ./model:/app/model
  - ./face_lib:/app/face_lib
  - ./sign_records:/app/sign_records
```

---

## ⚙️ 环境变量配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `CAMERA_INDEX` | 0 | 摄像头索引 |
| `MODEL_PATH` | model/yolov8s.pt | 模型路径 |
| `CONFIDENCE_THRESHOLD` | 0.5 | 置信度阈值 |
| `FRAME_WIDTH` | 640 | 帧宽度 |
| `FRAME_HEIGHT` | 480 | 帧高度 |

### 自定义配置

```bash
docker run -d \
  -e CAMERA_INDEX=1 \
  -e CONFIDENCE_THRESHOLD=0.6 \
  -e FRAME_WIDTH=1280 \
  -e FRAME_HEIGHT=720 \
  yolo-classroom
```

---

## 🔧 常见问题

### Q1: 摄像头无法访问？

**问题**：容器内无法访问主机摄像头

**解决方案**：

**Linux系统**：
```yaml
devices:
  - /dev/video0:/dev/video0
```

**Windows/Mac**：
- Docker Desktop默认支持摄像头映射
- 确保在Docker设置中启用了摄像头权限
- 或使用网络摄像头IP流替代

**替代方案**：使用手机摄像头功能，无需主机摄像头

---

### Q2: 模型文件未找到？

**问题**：启动时提示"YOLO model not found"

**解决方案**：

1. **方法一**：提前下载模型
```bash
mkdir -p model
# 下载yolov8s.pt到model目录
```

2. **方法二**：挂载本地model目录
```yaml
volumes:
  - ./model:/app/model
```

3. **方法三**：在Dockerfile中添加下载命令
```dockerfile
RUN wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt \
    -O model/yolov8s.pt
```

---

### Q3: 端口被占用？

**问题**：5000或8888端口已被其他程序占用

**解决方案**：修改端口映射

```yaml
ports:
  - "8080:5000"  # 主机8080 -> 容器5000
  - "9999:8888"  # 主机9999 -> 容器8888
```

访问时使用新端口：http://localhost:8080

---

### Q4: HTTPS证书生成失败？

**问题**：手机摄像头功能无法生成SSL证书

**解决方案**：

1. **检查OpenSSL是否安装**
```bash
docker exec -it yolo-classroom openssl version
```

2. **手动生成证书**
```bash
docker exec -it yolo-classroom bash
cd /app
openssl req -x509 -newkey rsa:4096 \
  -keyout key.pem -out cert.pem \
  -days 365 -nodes \
  -subj '/CN=localhost'
exit
```

3. **重启容器**
```bash
docker-compose restart
```

---

### Q5: 容器启动后立即退出？

**问题**：`docker ps`看不到运行的容器

**排查步骤**：

1. **查看日志**
```bash
docker logs yolo-classroom
```

2. **常见原因**：
   - 缺少模型文件 → 挂载model目录
   - 依赖安装失败 → 检查requirements.txt
   - 端口冲突 → 修改端口映射
   - 权限问题 → 使用sudo或调整权限

3. **调试模式运行**
```bash
docker run -it --rm yolo-classroom python web_app.py
```

---

### Q6: 性能优化建议？

**资源限制**：
```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 2G
    reservations:
      cpus: '1.0'
      memory: 1G
```

**GPU加速**（需要NVIDIA GPU）：
```yaml
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]
```

---

## 🛠️ 高级用法

### 进入容器调试

```bash
docker exec -it yolo-classroom bash
```

### 备份数据

```bash
# 备份人脸库
docker cp yolo-classroom:/app/face_lib ./backup/face_lib_$(date +%Y%m%d)

# 备份签到记录
docker cp yolo-classroom:/app/sign_records ./backup/sign_records_$(date +%Y%m%d)
```

### 更新镜像

```bash
# 拉取最新代码
git pull

# 重新构建
docker-compose build --no-cache

# 重启服务
docker-compose up -d
```

### 查看资源使用

```bash
docker stats yolo-classroom
```

---

## 📊 生产环境部署

### 使用Nginx反向代理

创建`nginx.conf`：
```nginx
events {
    worker_connections 1024;
}

http {
    upstream yolo_app {
        server yolo-classroom:5000;
    }

    server {
        listen 80;
        server_name your-domain.com;

        location / {
            proxy_pass http://yolo_app;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
    }
}
```

更新`docker-compose.yml`：
```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - yolo-classroom
```

### 启用HTTPS

```yaml
services:
  nginx:
    volumes:
      - ./ssl/cert.pem:/etc/nginx/ssl/cert.pem
      - ./ssl/key.pem:/etc/nginx/ssl/key.pem
```

---

## 🔍 监控和维护

### 健康检查

```bash
# 检查容器健康状态
docker inspect --format='{{.State.Health.Status}}' yolo-classroom

# 查看健康检查日志
docker inspect --format='{{json .State.Health}}' yolo-classroom | jq
```

### 自动重启策略

```yaml
restart: unless-stopped  # 除非手动停止，否则自动重启
# 或
restart: always          # 总是重启
# 或
restart: on-failure:5    # 失败时最多重启5次
```

### 日志管理

```bash
# 查看最近100行日志
docker logs --tail 100 yolo-classroom

# 实时跟踪日志
docker logs -f yolo-classroom

# 导出日志到文件
docker logs yolo-classroom > app.log 2>&1
```

---

## 📝 最佳实践

1. **始终使用数据卷**：确保持久化重要数据
2. **定期备份**：备份face_lib和sign_records
3. **资源限制**：为容器设置CPU和内存上限
4. **健康检查**：启用Docker健康检查机制
5. **日志轮转**：配置Docker日志驱动防止磁盘占满
6. **安全更新**：定期更新基础镜像和应用依赖
7. **网络隔离**：生产环境使用自定义网络

---

## 🆘 获取帮助

如遇到其他问题：

1. 查看容器日志：`docker logs yolo-classroom`
2. 进入容器调试：`docker exec -it yolo-classroom bash`
3. 查阅项目文档：[README.md](README.md)、[功能说明与使用方法.md](功能说明与使用方法.md)
4. 提交Issue到项目仓库

---

**祝部署顺利！** 🐳🎓
