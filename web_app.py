"""
Web应用入口文件
启动Flask Web服务
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.detect import YoloDetector
from core.count import PeopleCounter
from core.logger import LogManager
from core.roll_call import RollCallManager
from core.face_recognize import FaceRecognizer, FaceDatabase
from core.qrcode_camera import QRCodeCameraManager
from core.sign_sheet import SignSheetGenerator
from core.face_import import FaceImportManager
from core.web_server import WebServer


def main():
    """主函数"""
    
    # 初始化日志管理器
    log_manager = LogManager()
    logger = log_manager.get_logger()
    
    # 记录程序启动
    log_manager.log_execution_start()
    
    print("=" * 60)
    print("YOLO实时上课人数统计应用 - Web版 v1.4.0")
    print("=" * 60)
    
    try:
        # 配置参数
        MODEL_PATH = 'model/yolov8s.pt'
        CONFIDENCE_THRESHOLD = 0.5
        
        # 检查模型文件
        if not os.path.exists(MODEL_PATH):
            error_msg = f"模型文件不存在: {MODEL_PATH}"
            logger.error(error_msg)
            print(f"\n❌ 错误：{error_msg}")
            print("\n请按照以下步骤操作：")
            print("1. 下载YOLOv8预训练模型（yolov8s.pt）")
            print("2. 将模型文件放入 model/ 目录")
            print("\n下载地址：https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt")
            return
        
        logger.info(f"开始加载YOLO模型: {MODEL_PATH}")
        print("\n正在加载YOLO模型...")
        
        # 初始化检测器
        detector = YoloDetector(model_path=MODEL_PATH, confidence_threshold=CONFIDENCE_THRESHOLD)
        logger.info("YOLO模型加载成功")
        print("✓ 模型加载成功")
        
        # 初始化计数器
        counter = PeopleCounter()
        logger.info("人数计数器初始化成功")
        print("✓ 计数器初始化成功")
        
        # 初始化随机点名管理器
        roll_call_manager = RollCallManager(save_dir='roll_call_images')
        logger.info("随机点名管理器初始化成功")
        print("✓ 随机点名功能就绪")
        
        # 初始化人脸识别器
        face_db = FaceDatabase(db_dir='face_lib')
        face_recognizer = FaceRecognizer(face_db=face_db)
        logger.info("人脸识别器初始化成功")
        print("✓ 人脸识别功能就绪")
        
        # ==================== v1.4 新功能初始化 ====================
        
        # 初始化二维码摄像头管理器
        qrcode_camera_manager = QRCodeCameraManager(host='0.0.0.0', port=8888)
        logger.info("二维码摄像头管理器初始化成功")
        print("✓ 二维码手机摄像头功能就绪")
        
        # 初始化签到表生成器
        sign_sheet_generator = SignSheetGenerator(sign_records_dir='sign_records')
        logger.info("签到表生成器初始化成功")
        print("✓ 签到表生成功能就绪")
        
        # 初始化人脸导入管理器
        face_import_manager = FaceImportManager(face_db=face_db)
        logger.info("人脸导入管理器初始化成功")
        print("✓ 人脸批量导入功能就绪")
        
        # 创建并启动Web服务器（传入所有模块）
        server = WebServer(
            detector=detector, 
            counter=counter, 
            log_manager=log_manager,
            roll_call_manager=roll_call_manager,
            face_recognizer=face_recognizer,
            qrcode_camera_manager=qrcode_camera_manager,
            sign_sheet_generator=sign_sheet_generator,
            face_import_manager=face_import_manager
        )
        
        print("\n" + "=" * 60)
        print("即将启动Web服务...")
        print("=" * 60)
        print("\n提示：")
        print("1. 浏览器访问: http://localhost:5000")
        print("2. 按 Ctrl+C 可停止服务")
        print("=" * 60)
        
        # 运行Web服务器
        server.run(host='0.0.0.0', port=5000, debug=False)
        
    except KeyboardInterrupt:
        print("\n\n用户中断（Ctrl+C）")
        logger.warning("用户中断（Ctrl+C）")
    
    except Exception as e:
        error_msg = f"发生未预期的错误: {str(e)}"
        logger.error(error_msg)
        log_manager.log_exception(e, "主程序")
        print(f"\n❌ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 记录程序结束
        log_manager.log_execution_end()
        logger.info(f"日志文件已保存至: {log_manager.get_log_file_path()}")


if __name__ == "__main__":
    main()
