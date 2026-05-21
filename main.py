"""
YOLO实时上课人数统计应用 - 主入口文件

功能：
1. 调用摄像头实时采集视频流
2. 使用YOLO模型检测画面中的人体
3. 实时统计并显示上课人数
4. 按'q'键退出应用
"""

import cv2
import sys
import os
import time

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.detect import YoloDetector
from core.count import PeopleCounter
from core.logger import LogManager
from utils.helpers import resize_frame, draw_text_multiline


def main():
    """主函数"""
    
    # 初始化日志管理器
    log_manager = LogManager()
    logger = log_manager.get_logger()
    
    # 记录程序启动
    log_manager.log_execution_start()
    
    print("=" * 60)
    print("YOLO实时上课人数统计应用")
    print("=" * 60)
    
    # 配置参数
    CAMERA_INDEX = 0          # 摄像头索引（默认0）
    MODEL_PATH = 'model/yolov8s.pt'  # YOLO模型路径
    CONFIDENCE_THRESHOLD = 0.5  # 置信度阈值
    FRAME_WIDTH = 640          # 帧宽度
    FRAME_HEIGHT = 480         # 帧高度
    
    try:
        # 检查模型文件是否存在
        if not os.path.exists(MODEL_PATH):
            error_msg = f"模型文件不存在: {MODEL_PATH}"
            logger.error(error_msg)
            print(f"\n❌ 错误：{error_msg}")
            print("\n请按照以下步骤操作：")
            print("1. 下载YOLOv8预训练模型（yolov8s.pt）")
            print("2. 将模型文件放入 project/model/ 目录")
            print("\n下载地址：https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt")
            return
        
        logger.info(f"开始加载YOLO模型: {MODEL_PATH}")
        
        # 初始化YOLO检测器
        print("\n正在加载YOLO模型...")
        detector = YoloDetector(model_path=MODEL_PATH, confidence_threshold=CONFIDENCE_THRESHOLD)
        logger.info("YOLO模型加载成功")
        
        # 初始化人数计数器
        counter = PeopleCounter()
        logger.info("人数计数器初始化成功")
        print("✓ 人数计数器初始化成功")
        
        # 打开摄像头
        logger.info(f"正在打开摄像头 (索引: {CAMERA_INDEX})")
        print(f"\n正在打开摄像头 (索引: {CAMERA_INDEX})...")
        cap = cv2.VideoCapture(CAMERA_INDEX)
        
        if not cap.isOpened():
            error_msg = "无法打开摄像头"
            logger.error(error_msg)
            print("❌ 错误：无法打开摄像头")
            print("请检查：")
            print("1. 摄像头是否正确连接")
            print("2. 是否有其他程序正在使用摄像头")
            print("3. 摄像头驱动是否正常")
            return
        
        # 设置摄像头参数
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        
        actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(f"摄像头打开成功，分辨率: {actual_width}x{actual_height}")
        print("✓ 摄像头打开成功")
        
        logger.info("=" * 60)
        logger.info("应用启动成功，开始实时检测")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("使用说明：")
        print("- 实时显示检测画面和人数统计")
        print("- 按 'q' 键退出应用")
        print("- 按 'r' 键重置统计数据")
        print("=" * 60 + "\n")
        
        # 初始化帧计数器和时间
        frame_count = 0
        start_time = time.time()
        last_log_time = start_time
        
        # 主循环：实时检测
        while True:
            # 读取一帧图像
            ret, frame = cap.read()
            
            if not ret:
                error_msg = "无法读取摄像头画面"
                logger.error(error_msg)
                print("❌ 错误：无法读取摄像头画面")
                break
            
            frame_count += 1
            current_time = time.time()
            
            # 调整帧尺寸
            frame = resize_frame(frame, FRAME_WIDTH, FRAME_HEIGHT)
            
            try:
                # 执行YOLO人体检测
                results = detector.detect(frame)
                
                # 处理检测结果
                boxes, confidences, person_count = detector.process_detections(results)
                
                # 更新人数统计
                counter.update_count(person_count)
                
                # 在图像上绘制检测框
                frame_with_boxes = detector.draw_detections(frame.copy(), boxes, confidences)
                
                # 准备显示文本
                display_lines = counter.format_display_text()
                
                # 检查异常情况（可选：设置最小/最大人数阈值）
                anomaly_alert = counter.get_anomaly_alert(min_threshold=1, max_threshold=50)
                if anomaly_alert:
                    display_lines.insert(0, anomaly_alert)
                
                # 在图像上绘制统计信息
                frame_with_stats = draw_text_multiline(frame_with_boxes, display_lines, 
                                                      position=(10, 30), 
                                                      font_scale=0.6, 
                                                      color=(0, 255, 255), 
                                                      thickness=2)
                
                # 显示画面
                cv2.imshow('YOLO实时上课人数统计', frame_with_stats)
                
                # 每隔10秒记录一次运行状态
                if current_time - last_log_time >= 10:
                    elapsed = current_time - start_time
                    fps = frame_count / elapsed if elapsed > 0 else 0
                    logger.info(f"运行状态 - 时长: {elapsed:.0f}秒, 帧数: {frame_count}, FPS: {fps:.1f}, 当前人数: {person_count}")
                    last_log_time = current_time
                
            except Exception as e:
                error_msg = f"检测过程出错: {str(e)}"
                logger.error(error_msg)
                log_manager.log_exception(e, "检测循环")
                continue
            
            # 监听键盘输入
            key = cv2.waitKey(1) & 0xFF
            
            # 按'q'键退出
            if key == ord('q'):
                logger.info("用户主动退出应用")
                print("\n用户退出应用")
                break
            
            # 按'r'键重置统计
            elif key == ord('r'):
                counter.reset()
                logger.info("统计数据已重置")
                print("统计数据已重置")
        
        # 计算总运行时间
        total_duration = time.time() - start_time
        
        # 释放资源
        cap.release()
        cv2.destroyAllWindows()
        
        # 打印最终统计信息
        logger.info("=" * 60)
        logger.info("最终统计信息")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("最终统计信息：")
        final_stats = counter.get_statistics()
        for key, value in final_stats.items():
            stat_msg = f"  {key}: {value}"
            logger.info(stat_msg)
            print(stat_msg)
        
        logger.info(f"总处理帧数: {frame_count}")
        logger.info(f"平均FPS: {frame_count / total_duration:.2f}")
        logger.info("=" * 60)
        
        print("=" * 60)
        print("感谢使用！")
        
        # 记录程序结束
        log_manager.log_execution_end(duration=total_duration)
        logger.info(f"日志文件已保存至: {log_manager.get_log_file_path()}")
        
    except KeyboardInterrupt:
        duration = time.time() - start_time if 'start_time' in locals() else 0
        logger.warning("用户中断（Ctrl+C）")
        print("\n\n用户中断（Ctrl+C）")
        if 'cap' in locals():
            cap.release()
        cv2.destroyAllWindows()
        log_manager.log_execution_end(duration=duration)
    
    except Exception as e:
        duration = time.time() - start_time if 'start_time' in locals() else 0
        error_msg = f"发生未预期的错误: {str(e)}"
        logger.error(error_msg)
        log_manager.log_exception(e, "主程序")
        print(f"\n❌ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        if 'cap' in locals():
            cap.release()
        cv2.destroyAllWindows()
        log_manager.log_execution_end(duration=duration)


if __name__ == "__main__":
    main()
