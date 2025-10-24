#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音乐格式转换器 - 启动脚本
"""

import sys
import os
from pathlib import Path

def check_dependencies():
    """检查依赖是否安装"""
    dependencies = [
        ("PyQt6", "PyQt6"),
        ("pydub", "pydub"),
        ("ffmpeg-python", "ffmpeg"),
        ("cryptography", "cryptography"),
        ("mutagen", "mutagen")
    ]
    
    missing_deps = []
    
    for package_name, import_name in dependencies:
        try:
            __import__(import_name)
            print(f"✓ {package_name} 已安装")
        except ImportError:
            print(f"✗ {package_name} 未安装")
            missing_deps.append(package_name)
    
    if missing_deps:
        print(f"\n缺少以下依赖库: {', '.join(missing_deps)}")
        print("请运行: pip install -r requirements.txt")
        return False
    else:
        print("✓ 所有依赖库已安装")
        return True

def check_ffmpeg():
    """检查FFmpeg是否可用"""
    try:
        from pydub.utils import which
        if which("ffmpeg"):
            print("✓ FFmpeg已安装")
            return True
        else:
            print("✗ 未找到FFmpeg")
            print("\nFFmpeg是必需的音频处理工具，请选择安装方式:")
            print("1. 运行 install_ffmpeg.bat 自动安装")
            print("2. 手动下载安装")
            print("3. 继续运行（转换功能可能无法正常工作）")
            
            choice = input("\n请选择 [1-3]: ").strip()
            
            if choice == "1":
                print("\n正在启动自动安装程序...")
                import subprocess
                subprocess.run(["install_ffmpeg.bat"], shell=True)
                # 重新检查
                return check_ffmpeg()
            elif choice == "2":
                print("\n手动安装说明:")
                print("1. 访问 https://ffmpeg.org/download.html")
                print("2. 下载Windows版本ffmpeg")
                print("3. 解压到 C:\\ffmpeg 目录")
                print("4. 将 C:\\ffmpeg\\bin 添加到系统PATH环境变量")
                print("5. 重启命令行窗口后重新运行此程序")
                return False
            elif choice == "3":
                print("\n警告: 没有FFmpeg，音频转换功能将无法正常工作")
                return True
            else:
                print("无效选择，默认继续运行")
                return True
                
    except Exception as e:
        print(f"✗ 检查FFmpeg时出错: {e}")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("音乐格式转换器 - 启动检查")
    print("=" * 50)
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 检查FFmpeg
    if not check_ffmpeg():
        print("\nFFmpeg安装说明:")
        print("1. 访问 https://ffmpeg.org/download.html")
        print("2. 下载Windows版本")
        print("3. 解压到C:\\ffmpeg")
        print("4. 将C:\\ffmpeg\\bin添加到系统PATH环境变量")
        print("5. 重启命令行窗口")
        sys.exit(1)
    
    # 导入主应用程序
    try:
        from main import main as app_main
        print("\n✓ 启动应用程序...")
        app_main()
    except Exception as e:
        print(f"✗ 启动应用程序时出错: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()