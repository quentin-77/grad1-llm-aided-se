#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片水印工具
从图片EXIF信息中提取拍摄时间作为水印，并添加到图片上
"""

import os
import sys
import argparse
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from PIL.ExifTags import TAGS
import exifread


class WatermarkTool:
    def __init__(self):
        self.supported_formats = {'.jpg', '.jpeg', '.png', '.tiff', '.tif'}
    
    def get_exif_date(self, image_path):
        """
        从图片EXIF信息中提取拍摄日期
        返回格式化的日期字符串，如果无法获取则返回None
        """
        try:
            with open(image_path, 'rb') as f:
                tags = exifread.process_file(f, details=False)
                
                # 尝试不同的日期字段
                date_fields = ['EXIF DateTimeOriginal', 'EXIF DateTime', 'Image DateTime']
                
                for field in date_fields:
                    if field in tags:
                        date_str = str(tags[field])
                        # 解析日期格式：YYYY:MM:DD HH:MM:SS
                        if ':' in date_str:
                            try:
                                date_obj = datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
                                return date_obj.strftime('%Y年%m月%d日')
                            except ValueError:
                                continue
                
                return None
                
        except Exception as e:
            print(f"读取EXIF信息失败 {image_path}: {e}")
            return None
    
    def get_watermark_position(self, image_size, text_size, position):
        """
        根据位置参数计算水印的坐标
        """
        img_width, img_height = image_size
        text_width, text_height = text_size
        
        # 添加一些边距
        margin = 20
        
        if position == 'top-left':
            return (margin, margin)
        elif position == 'top-right':
            return (img_width - text_width - margin, margin)
        elif position == 'bottom-left':
            return (margin, img_height - text_height - margin)
        elif position == 'bottom-right':
            return (img_width - text_width - margin, img_height - text_height - margin)
        elif position == 'center':
            return ((img_width - text_width) // 2, (img_height - text_height) // 2)
        else:
            # 默认右下角
            return (img_width - text_width - margin, img_height - text_height - margin)
    
    def add_watermark(self, image_path, output_path, watermark_text, font_size=24, 
                     color='white', position='bottom-right'):
        """
        为图片添加水印
        """
        try:
            # 打开图片
            image = Image.open(image_path)
            
            # 创建绘图对象
            draw = ImageDraw.Draw(image)
            
            # 尝试加载字体，如果失败则使用默认字体
            script_dir = os.path.dirname(__file__)
            font_filename = "NotoSansSC-VariableFont_wght.ttf"
            font_path = os.path.join(script_dir, font_filename)
            
            try:
                font = ImageFont.truetype(font_path, font_size)
            except IOError:
                print(f"错误：无法在路径 '{font_path}' 找到字体文件。")
                print("将使用默认字体，这可能导致中文字符显示为方框。")
                font = ImageFont.load_default()
            
            # 获取文本尺寸
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # 计算水印位置
            pos = self.get_watermark_position(image.size, (text_width, text_height), position)
            
            # 添加文字阴影效果（可选）
            shadow_offset = 2
            shadow_color = 'black'
            draw.text((pos[0] + shadow_offset, pos[1] + shadow_offset), 
                     watermark_text, font=font, fill=shadow_color)
            
            # 绘制水印文字
            draw.text(pos, watermark_text, font=font, fill=color)
            
            # 保存图片
            image.save(output_path, quality=95)
            return True
            
        except Exception as e:
            print(f"添加水印失败 {image_path}: {e}")
            return False
    
    def process_directory(self, input_dir, font_size=24, color='white', position='bottom-right'):
        """
        处理目录中的所有图片文件
        """
        input_path = Path(input_dir)
        
        if not input_path.exists():
            print(f"错误：目录不存在 {input_dir}")
            return False
        
        if not input_path.is_dir():
            print(f"错误：路径不是目录 {input_dir}")
            return False
        
        # 创建输出目录（作为原目录的子目录）
        output_dir = input_path / f"{input_path.name}_watermark"
        output_dir.mkdir(exist_ok=True)
        
        # 获取所有支持的图片文件
        image_files = []
        for ext in self.supported_formats:
            image_files.extend(input_path.glob(f"*{ext}"))
            image_files.extend(input_path.glob(f"*{ext.upper()}"))
        
        if not image_files:
            print(f"在目录 {input_dir} 中没有找到支持的图片文件")
            return False
        
        print(f"找到 {len(image_files)} 个图片文件")
        print(f"输出目录：{output_dir}")
        
        success_count = 0
        
        for image_file in image_files:
            print(f"处理文件：{image_file.name}")
            
            # 获取EXIF日期作为水印文本
            watermark_text = self.get_exif_date(image_file)
            
            if watermark_text is None:
                print(f"  警告：无法获取 {image_file.name} 的拍摄日期，跳过")
                continue
            
            # 生成输出文件名
            output_file = output_dir / image_file.name
            
            # 添加水印
            if self.add_watermark(image_file, output_file, watermark_text, 
                                font_size, color, position):
                print(f"  成功：{watermark_text}")
                success_count += 1
            else:
                print(f"  失败：无法添加水印")
        
        print(f"\n处理完成！成功处理 {success_count}/{len(image_files)} 个文件")
        return True


def main():
    parser = argparse.ArgumentParser(description='图片水印工具 - 从EXIF信息提取拍摄时间作为水印')
    parser.add_argument('input_dir', help='输入图片目录路径')
    parser.add_argument('--font-size', type=int, default=100, help='字体大小 (默认: 100)')
    parser.add_argument('--color', default='white', help='水印颜色 (默认: white)')
    parser.add_argument('--position', choices=['top-left', 'top-right', 'bottom-left', 'bottom-right', 'center'], 
                       default='bottom-right', help='水印位置 (默认: bottom-right)')
    
    args = parser.parse_args()
    
    # 创建水印工具实例
    tool = WatermarkTool()
    
    # 处理目录
    success = tool.process_directory(
        args.input_dir, 
        args.font_size, 
        args.color, 
        args.position
    )
    
    if success:
        print("程序执行完成！")
    else:
        print("程序执行失败！")
        sys.exit(1)


if __name__ == '__main__':
    main()
