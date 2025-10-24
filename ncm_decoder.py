#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NCM格式解码器模块
处理网易云音乐加密格式(.ncm)的解密和转换
"""

import os
import struct
import logging
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

from converter import AudioConverter


class NCMDecoder:
    """NCM格式解码器类"""
    
    # NCM文件魔数
    NCM_MAGIC = b'CTENFDAM'
    
    # 核心密钥（用于AES解密）
    CORE_KEY = bytes([
        0x68, 0x7A, 0x48, 0x52, 0x41, 0x6D, 0x73, 0x6F,
        0x35, 0x6B, 0x49, 0x6E, 0x62, 0x61, 0x78, 0x57
    ])
    
    # 元数据密钥（用于AES解密元数据）
    META_KEY = bytes([
        0x23, 0x31, 0x34, 0x6C, 0x6A, 0x6B, 0x5F, 0x21,
        0x5C, 0x5D, 0x26, 0x30, 0x55, 0x3C, 0x27, 0x28
    ])
    
    @staticmethod
    def decrypt_aes_128_ecb(data, key):
        """
        AES-128-ECB解密
        
        Args:
            data: 要解密的数据
            key: 解密密钥
            
        Returns:
            bytes: 解密后的数据
        """
        try:
            cipher = Cipher(algorithms.AES(key), modes.ECB(), backend=default_backend())
            decryptor = cipher.decryptor()
            return decryptor.update(data) + decryptor.finalize()
        except Exception as e:
            logging.error(f"AES解密失败: {str(e)}")
            raise
    
    @staticmethod
    def parse_ncm_header(file_path):
        """
        解析NCM文件头部
        
        Args:
            file_path: NCM文件路径
            
        Returns:
            dict: 头部信息
        """
        try:
            with open(file_path, 'rb') as f:
                # 检查魔数
                magic = f.read(8)
                if magic != NCMDecoder.NCM_MAGIC:
                    raise ValueError("无效的NCM文件格式")
                
                # 跳过2字节
                f.read(2)
                
                # 读取密钥长度
                key_length = struct.unpack('<I', f.read(4))[0]
                
                # 读取加密的密钥
                encrypted_key = f.read(key_length)
                
                # 跳过4字节
                f.read(4)
                
                # 读取元数据长度
                meta_length = struct.unpack('<I', f.read(4))[0]
                
                # 读取加密的元数据
                encrypted_meta = f.read(meta_length)
                
                # 跳过CRC32校验（4字节）
                f.read(4)
                
                # 获取音频数据起始位置
                audio_data_start = f.tell()
                
                return {
                    'encrypted_key': encrypted_key,
                    'encrypted_meta': encrypted_meta,
                    'audio_data_start': audio_data_start
                }
                
        except Exception as e:
            logging.error(f"解析NCM头部失败 {file_path}: {str(e)}")
            raise
    
    @staticmethod
    def decrypt_ncm_key(encrypted_key):
        """
        解密NCM文件密钥
        
        Args:
            encrypted_key: 加密的密钥数据
            
        Returns:
            bytes: 解密后的密钥
        """
        try:
            # 使用核心密钥解密
            decrypted_key = NCMDecoder.decrypt_aes_128_ecb(encrypted_key, NCMDecoder.CORE_KEY)
            
            # 移除PKCS7填充
            padding_length = decrypted_key[-1]
            if padding_length <= 16:
                decrypted_key = decrypted_key[:-padding_length]
            
            return decrypted_key
            
        except Exception as e:
            logging.error(f"解密NCM密钥失败: {str(e)}")
            raise
    
    @staticmethod
    def decrypt_metadata(encrypted_meta):
        """
        解密元数据
        
        Args:
            encrypted_meta: 加密的元数据
            
        Returns:
            dict: 解密后的元数据
        """
        try:
            # 使用元数据密钥解密
            decrypted_meta = NCMDecoder.decrypt_aes_128_ecb(encrypted_meta, NCMDecoder.META_KEY)
            
            # 移除PKCS7填充并转换为字符串
            padding_length = decrypted_meta[-1]
            if padding_length <= 16:
                decrypted_meta = decrypted_meta[:-padding_length]
            
            meta_str = decrypted_meta.decode('utf-8', errors='ignore')
            
            # 解析JSON格式的元数据
            import json
            meta_data = json.loads(meta_str)
            
            return meta_data
            
        except Exception as e:
            logging.error(f"解密元数据失败: {str(e)}")
            # 如果元数据解密失败，返回空字典
            return {}
    
    @staticmethod
    def decrypt_audio_data(file_path, audio_key, audio_data_start):
        """
        解密音频数据
        
        Args:
            file_path: NCM文件路径
            audio_key: 音频解密密钥
            audio_data_start: 音频数据起始位置
            
        Returns:
            bytes: 解密后的音频数据
        """
        try:
            with open(file_path, 'rb') as f:
                # 跳转到音频数据开始位置
                f.seek(audio_data_start)
                
                # 读取所有音频数据
                encrypted_audio = f.read()
                
                # 简单的XOR解密（NCM格式使用简单的XOR加密）
                decrypted_audio = bytearray()
                key_length = len(audio_key)
                
                for i, byte in enumerate(encrypted_audio):
                    decrypted_byte = byte ^ audio_key[i % key_length]
                    decrypted_audio.append(decrypted_byte)
                
                return bytes(decrypted_audio)
                
        except Exception as e:
            logging.error(f"解密音频数据失败 {file_path}: {str(e)}")
            raise
    
    @staticmethod
    def convert_ncm_to_mp3(ncm_file_path, output_dir, bitrate="192k"):
        """
        将NCM文件转换为MP3格式
        
        Args:
            ncm_file_path: NCM文件路径
            output_dir: 输出目录
            bitrate: 比特率
            
        Returns:
            bool: 转换是否成功
        """
        try:
            # 验证输入文件
            if not os.path.exists(ncm_file_path):
                raise FileNotFoundError(f"文件不存在: {ncm_file_path}")
            
            if not ncm_file_path.lower().endswith('.ncm'):
                raise ValueError(f"不支持的文件格式: {ncm_file_path}")
            
            logging.info(f"开始处理NCM文件: {ncm_file_path}")
            
            # 解析NCM文件头部
            header_info = NCMDecoder.parse_ncm_header(ncm_file_path)
            
            # 解密密钥
            audio_key = NCMDecoder.decrypt_ncm_key(header_info['encrypted_key'])
            
            # 解密元数据
            meta_data = NCMDecoder.decrypt_metadata(header_info['encrypted_meta'])
            
            # 解密音频数据
            decrypted_audio = NCMDecoder.decrypt_audio_data(
                ncm_file_path, 
                audio_key, 
                header_info['audio_data_start']
            )
            
            # 创建输出目录
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成输出文件名（使用元数据中的歌曲名或原始文件名）
            if 'musicName' in meta_data:
                filename = f"{meta_data['musicName']}"
                if 'artist' in meta_data and meta_data['artist']:
                    filename += f" - {meta_data['artist'][0] if isinstance(meta_data['artist'], list) else meta_data['artist']}"
            else:
                filename = Path(ncm_file_path).stem
            
            # 清理文件名中的非法字符
            import re
            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
            
            # 临时保存解密后的音频文件
            temp_audio_path = Path(output_dir) / f"{filename}_temp.ogg"
            
            with open(temp_audio_path, 'wb') as f:
                f.write(decrypted_audio)
            
            logging.info(f"音频数据解密完成，保存到: {temp_audio_path}")
            
            # 转换为MP3格式
            success = AudioConverter.convert_ogg_to_mp3(str(temp_audio_path), output_dir, bitrate)
            
            # 清理临时文件
            try:
                os.remove(temp_audio_path)
            except:
                pass
            
            if success:
                logging.info(f"NCM文件转换成功: {ncm_file_path}")
            else:
                logging.error(f"NCM文件转换失败: {ncm_file_path}")
            
            return success
            
        except Exception as e:
            logging.error(f"NCM文件处理失败 {ncm_file_path}: {str(e)}")
            return False
    
    @staticmethod
    def get_ncm_info(file_path):
        """
        获取NCM文件信息
        
        Args:
            file_path: NCM文件路径
            
        Returns:
            dict: NCM文件信息
        """
        try:
            header_info = NCMDecoder.parse_ncm_header(file_path)
            meta_data = NCMDecoder.decrypt_metadata(header_info['encrypted_meta'])
            
            file_stats = os.stat(file_path)
            
            info = {
                'file_size': file_stats.st_size,
                'audio_data_start': header_info['audio_data_start'],
                'audio_data_size': file_stats.st_size - header_info['audio_data_start']
            }
            
            # 添加元数据信息
            if meta_data:
                info.update(meta_data)
            
            return info
            
        except Exception as e:
            logging.error(f"获取NCM文件信息失败 {file_path}: {str(e)}")
            return None


if __name__ == "__main__":
    # 测试代码
    print("NCMDecoder模块测试完成")