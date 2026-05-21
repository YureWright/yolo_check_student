"""
签到表生成与现场留档模块
负责自动生成签到表格和现场照片存档
"""

import cv2
import os
import json
import csv
from datetime import datetime
from openpyxl import Workbook
from openpyxl.cell.cell import MergedCell

class SignSheetGenerator:
    """签到表生成器"""
    
    def __init__(self, sign_records_dir='sign_records'):
        """
        初始化签到表生成器
        
        Args:
            sign_records_dir: 签到记录存储目录
        """
        self.sign_records_dir = sign_records_dir
        self.photos_dir = os.path.join(sign_records_dir, 'photos')
        self.sheets_dir = os.path.join(sign_records_dir, 'sheets')
        
        # 创建目录
        for dir_path in [sign_records_dir, self.photos_dir, self.sheets_dir]:
            if not os.path.exists(dir_path):
                os.makedirs(dir_path)
    
    def generate_sign_sheet(self, face_recognizer, current_frame=None):
        """
        生成签到表和现场照片
        
        Args:
            face_recognizer: 人脸识别器实例
            current_frame: 当前视频帧（用于现场留档）
            
        Returns:
            dict: 生成结果
        """
        try:
            timestamp = datetime.now()
            date_str = timestamp.strftime("%Y%m%d")
            time_str = timestamp.strftime("%H%M%S")
            
            # 1. 获取人脸库所有学生信息
            all_students = face_recognizer.face_db.get_all_faces()
            
            # 2. 执行实时人脸识别，获取已到场人员
            if current_frame is not None:
                recognition_results = face_recognizer.detect_and_recognize(current_frame)
                present_student_ids = set()
                
                for result in recognition_results:
                    if result.get('matched') and result.get('face_id'):
                        present_student_ids.add(result['face_id'])
            else:
                present_student_ids = set()
            
            # 3. 构建签到数据
            sign_data = []
            for face_id, info in all_students.items():
                student_info = {
                    '学号': info.get('student_id', ''),
                    '姓名': info.get('name', ''),
                    '班级': info.get('extra_info', {}).get('class', ''),
                    '签到状态': '已到场' if face_id in present_student_ids else '未到场',
                    '签到时间': timestamp.strftime("%Y-%m-%d %H:%M:%S") if face_id in present_student_ids else '',
                    '备注': ''
                }
                sign_data.append(student_info)
            
            # 4. 生成Excel签到表
            excel_path = self._generate_excel_sheet(sign_data, date_str, time_str)
            
            # 5. 生成CSV签到表
            csv_path = self._generate_csv_sheet(sign_data, date_str, time_str)
            
            # 6. 保存现场照片
            photo_path = None
            if current_frame is not None:
                photo_path = self._save_scene_photo(current_frame, date_str, time_str)
            
            # 7. 生成统计信息
            total_count = len(all_students)
            present_count = len(present_student_ids)
            absent_count = total_count - present_count
            
            return {
                'success': True,
                'excel_path': excel_path,
                'csv_path': csv_path,
                'photo_path': photo_path,
                'statistics': {
                    'total': total_count,
                    'present': present_count,
                    'absent': absent_count,
                    'attendance_rate': f"{(present_count/total_count*100) if total_count > 0 else 0:.1f}%"
                },
                'message': f'签到表生成成功！应到{total_count}人，实到{present_count}人'
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'签到表生成失败: {str(e)}'
            }
    
    def _generate_excel_sheet(self, sign_data, date_str, time_str):
        """生成Excel签到表"""
        filename = f"签到表_{date_str}_{time_str}.xlsx"
        excel_path = os.path.join(self.sheets_dir, filename)
        
        wb = Workbook()
        ws = wb.active
        ws.title = f"签到表_{date_str}"
        
        # 添加标题
        ws.merge_cells('A1:F1')
        ws['A1'] = f'课堂签到表 - {date_str}'
        ws['A1'].font = ws['A1'].font.copy(bold=True, size=16)
        ws['A1'].alignment = ws['A1'].alignment.copy(horizontal='center')
        
        # 添加表头
        headers = ['学号', '姓名', '班级', '签到状态', '签到时间', '备注']
        ws.append(headers)
        
        # 设置表头样式
        for cell in ws[2]:
            cell.font = cell.font.copy(bold=True)
            cell.fill = cell.fill.copy(patternType='solid', fgColor='CCCCCC')
        
        # 添加数据
        for student in sign_data:
            row = [
                student['学号'],
                student['姓名'],
                student['班级'],
                student['签到状态'],
                student['签到时间'],
                student['备注']
            ]
            ws.append(row)
        
        # 自动调整列宽
        for column_cells in ws.columns:
            max_length = 0
            # 获取第一个非合并单元格的列字母
            first_cell = None
            for cell in column_cells:
                if not isinstance(cell, MergedCell):
                    first_cell = cell
                    break
            
            if first_cell is None:
                continue
                
            column_letter = first_cell.column_letter
            
            for cell in column_cells:
                try:
                    if cell.value and len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # 保存Excel文件
        os.makedirs(os.path.dirname(excel_path), exist_ok=True)
        wb.save(excel_path)
        
        return excel_path
    
    def _generate_csv_sheet(self, sign_data, date_str, time_str):
        """生成CSV签到表"""
        filename = f"签到表_{date_str}_{time_str}.csv"
        filepath = os.path.join(self.sheets_dir, filename)
        
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=['学号', '姓名', '班级', '签到状态', '签到时间', '备注'])
            writer.writeheader()
            writer.writerows(sign_data)
        
        return filepath
    
    def _save_scene_photo(self, frame, date_str, time_str):
        """保存现场照片"""
        filename = f"现场照片_{date_str}_{time_str}.jpg"
        filepath = os.path.join(self.photos_dir, filename)
        
        cv2.imwrite(filepath, frame)
        
        return filepath
    
    def get_sign_records_list(self):
        """获取签到记录列表"""
        records = []
        
        if os.path.exists(self.sheets_dir):
            for filename in os.listdir(self.sheets_dir):
                if filename.endswith('.xlsx') or filename.endswith('.csv'):
                    filepath = os.path.join(self.sheets_dir, filename)
                    records.append({
                        'filename': filename,
                        'filepath': filepath,
                        'type': 'excel' if filename.endswith('.xlsx') else 'csv',
                        'created_time': datetime.fromtimestamp(os.path.getctime(filepath)).strftime("%Y-%m-%d %H:%M:%S")
                    })
        
        return sorted(records, key=lambda x: x['created_time'], reverse=True)