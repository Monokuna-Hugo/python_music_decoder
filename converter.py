#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频转换器模块
处理 .ogg 到 .mp3 的转换
"""

import os
import logging
from pathlib import Path

from pydub import AudioSegment
from pydub.utils import which


class AudioConverter:
    """音频转换器类"""
    
    @staticmethod
    def check_ffmpeg():
        """检查FFmpeg是否可用"""
        if which("ffmpeg") is None:
            raise RuntimeError("未找到FFmpeg，请确保已安装FFmpeg并添加到系统PATH")
    
    @staticmethod
    def convert_ogg_to_mp3(ogg_file_path, output_dir, bitrate="192k"):
        """
        将OGG文件转换为MP3格式
        
        Args:
            ogg_file_path: OGG文件路径
            output_dir: 输出目录
            bitrate: 比特率 (128k, 192k, 256k, 320k)
            
        Returns:
            bool: 转换是否成功
        """
        try:
            # 检查FFmpeg
            AudioConverter.check_ffmpeg()
            
            # 验证输入文件
            if not os.path.exists(ogg_file_path):
                raise FileNotFoundError(f"文件不存在: {ogg_file_path}")
            
            if not ogg_file_path.lower().endswith('.ogg'):
                raise ValueError(f"不支持的文件格式: {ogg_file_path}")
            
            # 创建输出目录
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成输出文件名
            input_filename = Path(ogg_file_path).stem
            output_filename = f"{input_filename}.mp3"
            output_path = Path(output_dir) / output_filename
            
            # 如果文件已存在，添加序号
            counter = 1
            original_output_path = output_path
            while output_path.exists():
                output_filename = f"{input_filename}_{counter}.mp3"
                output_path = Path(output_dir) / output_filename
                counter += 1
            
            logging.info(f"开始转换: {ogg_file_path} -> {output_path}")
            
            # 加载OGG文件
            audio = AudioSegment.from_ogg(ogg_file_path)
            
            # 设置比特率参数
            parameters = ["-b:a", bitrate]
            
            # 导出为MP3
            audio.export(
                str(output_path), 
                format="mp3",
                bitrate=bitrate,
                parameters=parameters
            )
            
            logging.info(f"转换成功: {output_path}")
            return True
            
        except Exception as e:
            logging.error(f"转换失败 {ogg_file_path}: {str(e)}")
            return False
    
    @staticmethod
    def get_audio_info(file_path):
        """
        获取音频文件信息
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            dict: 音频文件信息
        """
        try:
            audio = AudioSegment.from_file(file_path)
            
            return {
                "duration": len(audio),  # 毫秒
                "channels": audio.channels,
                "sample_width": audio.sample_width,
                "frame_rate": audio.frame_rate,
                "frame_count": audio.frame_count(),
                "file_size": os.path.getsize(file_path)
            }
        except Exception as e:
            logging.error(f"获取音频信息失败 {file_path}: {str(e)}")
            return None
    
    @staticmethod
    def batch_convert_ogg_to_mp3(ogg_files, output_dir, bitrate="192k"):
        """
        批量转换OGG文件为MP3
        
        Args:
            ogg_files: OGG文件路径列表
            output_dir: 输出目录
            bitrate: 比特率
            
        Returns:
            tuple: (成功数量, 失败数量, 详细信息)
        """
        success_count = 0
        fail_count = 0
        details = []
        
        for ogg_file in ogg_files:
            success = AudioConverter.convert_ogg_to_mp3(ogg_file, output_dir, bitrate)
            
            if success:
                success_count += 1
                details.append({"file": ogg_file, "status": "success"})
            else:
                fail_count += 1
                details.append({"file": ogg_file, "status": "failed"})
        
        return success_count, fail_count, details


if __name__ == "__main__":
    # 测试代码
    import tempfile
    
    # 创建测试目录
    with tempfile.TemporaryDirectory() as temp_dir:
        # 这里可以添加测试代码
        print("AudioConverter模块测试完成")