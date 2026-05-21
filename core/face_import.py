"""
人脸批量导入模块
负责未匹配人脸的提取、标注和入库
"""

import cv2
import os
import json
from datetime import datetime


class FaceImportManager:
    """人脸批量导入管理器"""
    
    def __init__(self, face_db):
        """
        初始化人脸导入管理器
        
        Args:
            face_db: FaceDatabase实例
        """
        self.face_db = face_db
        self.pending_faces = []  # 待处理的人脸列表
    
    def extract_unmatched_faces(self, frame, recognition_results):
        """
        从识别结果中提取未匹配的人脸
        
        Args:
            frame: 当前视频帧
            recognition_results: 人脸识别结果列表
            
        Returns:
            list: 未匹配人脸信息列表
        """
        unmatched_faces = []
        
        for result in recognition_results:
            if not result.get('matched') and 'box' in result:
                x1, y1, x2, y2 = result['box']
                
                # 截取人脸图像
                face_img = frame[y1:y2, x1:x2]
                
                if face_img.size > 0:
                    # 生成临时ID
                    temp_id = f"temp_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
                    
                    # 保存临时文件
                    temp_path = os.path.join('temp_faces', f"{temp_id}.jpg")
                    os.makedirs('temp_faces', exist_ok=True)
                    cv2.imwrite(temp_path, face_img)
                    
                    unmatched_faces.append({
                        'temp_id': temp_id,
                        'image_path': temp_path,
                        'box': result['box'],
                        'confidence': result.get('confidence', 0),
                        'timestamp': datetime.now().isoformat()
                    })
        
        self.pending_faces = unmatched_faces
        return unmatched_faces
    
    def add_new_person(self, temp_id, name, student_id, extra_info=None):
        """
        添加全新人员到人脸库
        
        Args:
            temp_id: 临时人脸ID
            name: 姓名
            student_id: 学号
            extra_info: 额外信息字典
            
        Returns:
            dict: 操作结果
        """
        try:
            # 查找临时文件
            temp_face = next((f for f in self.pending_faces if f['temp_id'] == temp_id), None)
            
            if not temp_face:
                return {
                    'success': False,
                    'message': '未找到对应的人脸数据'
                }
            
            # 读取人脸图片
            face_image = cv2.imread(temp_face['image_path'])
            
            # 添加到数据库（需要传入face_image）
            result = self.face_db.add_face(face_image, name, student_id, extra_info or {})
            face_id = result.get('face_id', '')
            
            # 清理临时文件
            if os.path.exists(temp_face['image_path']):
                os.remove(temp_face['image_path'])
            
            # 从待处理列表中移除
            self.pending_faces = [f for f in self.pending_faces if f['temp_id'] != temp_id]
            
            return {
                'success': True,
                'face_id': face_id,
                'message': f'成功添加新人员: {name} ({student_id})'
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'添加失败: {str(e)}'
            }
    
    def add_sample_to_existing(self, temp_id, existing_face_id):
        """
        为已有人员添加新样本
        
        Args:
            temp_id: 临时人脸ID
            existing_face_id: 已存在的人脸ID
            
        Returns:
            dict: 操作结果
        """
        try:
            # 查找临时文件
            temp_face = next((f for f in self.pending_faces if f['temp_id'] == temp_id), None)
            
            if not temp_face:
                return {
                    'success': False,
                    'message': '未找到对应的人脸数据'
                }
            
            # 检查是否已存在该人员
            if existing_face_id not in self.face_db.face_info:
                return {
                    'success': False,
                    'message': '未找到对应的人员档案'
                }
            
            # 生成新的样本文件名
            sample_count = self.face_db.face_info[existing_face_id].get('sample_count', 1)
            new_filename = f"{existing_face_id}_sample{sample_count + 1}.jpg"
            new_filepath = os.path.join(self.face_db.faces_dir, new_filename)
            
            # 复制样本图片
            import shutil
            shutil.copy2(temp_face['image_path'], new_filepath)
            
            # 更新人脸信息
            existing_info = self.face_db.face_info[existing_face_id]
            existing_info['sample_count'] = sample_count + 1
            
            # 如果有samples列表，追加；否则创建
            if 'samples' not in existing_info:
                existing_info['samples'] = [existing_info['filename']]
            
            existing_info['samples'].append(new_filename)
            existing_info['last_updated'] = datetime.now().isoformat()
            
            # 保存更新
            self.face_db.save_face_info()
            
            # 清理临时文件
            if os.path.exists(temp_face['image_path']):
                os.remove(temp_face['image_path'])
            
            # 从待处理列表中移除
            self.pending_faces = [f for f in self.pending_faces if f['temp_id'] != temp_id]
            
            person_name = existing_info.get('name', '未知')
            return {
                'success': True,
                'message': f'成功为 {person_name} 添加新样本'
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'添加样本失败: {str(e)}'
            }
    
    def get_pending_faces(self):
        """获取待处理的人脸列表"""
        return self.pending_faces
    
    def clear_pending_faces(self):
        """清空待处理的人脸"""
        # 清理所有临时文件
        for face in self.pending_faces:
            if os.path.exists(face['image_path']):
                os.remove(face['image_path'])
        
        self.pending_faces = []
        return True