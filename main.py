#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音乐格式转换应用程序
支持 .ogg 和 .ncm 格式转换为 .mp3 格式
"""

import sys
import os
import logging
from pathlib import Path

from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QProgressBar, QListWidget, 
                             QFileDialog, QMessageBox, QComboBox, QLineEdit,
                             QWidget, QGroupBox, QCheckBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSettings
from PyQt6.QtGui import QDragEnterEvent, QDropEvent

from converter import AudioConverter
from ncm_decoder import NCMDecoder


class ConversionThread(QThread):
    """音频转换线程"""
    progress_updated = pyqtSignal(int, str)  # 进度百分比, 当前文件名
    conversion_finished = pyqtSignal(bool, str)  # 成功状态, 消息
    file_converted = pyqtSignal(str, bool)  # 文件名, 是否成功
    
    def __init__(self, file_paths, output_dir, bitrate):
        super().__init__()
        self.file_paths = file_paths
        self.output_dir = output_dir
        self.bitrate = bitrate
        self.is_running = True
    
    def run(self):
        """执行转换任务"""
        total_files = len(self.file_paths)
        
        for index, file_path in enumerate(self.file_paths):
            if not self.is_running:
                break
                
            try:
                # 更新进度
                progress = int((index / total_files) * 100)
                self.progress_updated.emit(progress, f"正在转换: {os.path.basename(file_path)}")
                
                # 根据文件类型选择转换器
                if file_path.lower().endswith('.ncm'):
                    success = NCMDecoder.convert_ncm_to_mp3(file_path, self.output_dir, self.bitrate)
                elif file_path.lower().endswith('.ogg'):
                    success = AudioConverter.convert_ogg_to_mp3(file_path, self.output_dir, self.bitrate)
                else:
                    self.file_converted.emit(file_path, False)
                    continue
                
                self.file_converted.emit(file_path, success)
                
            except Exception as e:
                logging.error(f"转换文件 {file_path} 时出错: {str(e)}")
                self.file_converted.emit(file_path, False)
        
        self.conversion_finished.emit(True, "转换完成")
    
    def stop(self):
        """停止转换"""
        self.is_running = False


class MusicConverterApp(QMainWindow):
    """主应用程序窗口"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.init_settings()
        self.conversion_thread = None
        
        # 设置日志
        self.setup_logging()
    
    def setup_logging(self):
        """设置日志记录"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('converter.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def init_settings(self):
        """初始化应用程序设置"""
        self.settings = QSettings("MusicConverter", "AudioConverter")
        
        # 默认设置
        if not self.settings.value("last_output_dir"):
            self.settings.setValue("last_output_dir", str(Path.home() / "Music"))
        if not self.settings.value("bitrate"):
            self.settings.setValue("bitrate", "192k")
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("音乐格式转换器")
        self.setMinimumSize(800, 600)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 文件选择区域
        file_group = QGroupBox("文件选择")
        file_layout = QVBoxLayout(file_group)
        
        # 文件选择按钮
        button_layout = QHBoxLayout()
        self.select_file_btn = QPushButton("选择文件")
        self.select_folder_btn = QPushButton("选择文件夹")
        self.clear_list_btn = QPushButton("清空列表")
        
        button_layout.addWidget(self.select_file_btn)
        button_layout.addWidget(self.select_folder_btn)
        button_layout.addWidget(self.clear_list_btn)
        
        # 文件列表
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        
        file_layout.addLayout(button_layout)
        file_layout.addWidget(QLabel("待转换文件:"))
        file_layout.addWidget(self.file_list)
        
        # 设置区域
        settings_group = QGroupBox("转换设置")
        settings_layout = QHBoxLayout(settings_group)
        
        settings_layout.addWidget(QLabel("输出目录:"))
        self.output_dir_edit = QLineEdit()
        self.select_output_btn = QPushButton("选择")
        
        settings_layout.addWidget(self.output_dir_edit)
        settings_layout.addWidget(self.select_output_btn)
        
        settings_layout.addWidget(QLabel("比特率:"))
        self.bitrate_combo = QComboBox()
        self.bitrate_combo.addItems(["128k", "192k", "256k", "320k"])
        settings_layout.addWidget(self.bitrate_combo)
        
        # 进度显示区域
        progress_group = QGroupBox("转换进度")
        progress_layout = QVBoxLayout(progress_group)
        
        self.status_label = QLabel("准备就绪")
        self.progress_bar = QProgressBar()
        self.current_file_label = QLabel("")
        
        progress_layout.addWidget(self.status_label)
        progress_layout.addWidget(self.progress_bar)
        progress_layout.addWidget(self.current_file_label)
        
        # 控制按钮
        control_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始转换")
        self.stop_btn = QPushButton("停止转换")
        self.stop_btn.setEnabled(False)
        
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        
        # 添加到主布局
        main_layout.addWidget(file_group)
        main_layout.addWidget(settings_group)
        main_layout.addWidget(progress_group)
        main_layout.addLayout(control_layout)
        
        # 连接信号
        self.connect_signals()
        
        # 启用拖拽
        self.setAcceptDrops(True)
        
        # 加载设置
        self.load_settings()
    
    def connect_signals(self):
        """连接信号和槽"""
        self.select_file_btn.clicked.connect(self.select_files)
        self.select_folder_btn.clicked.connect(self.select_folder)
        self.clear_list_btn.clicked.connect(self.clear_file_list)
        self.select_output_btn.clicked.connect(self.select_output_directory)
        self.start_btn.clicked.connect(self.start_conversion)
        self.stop_btn.clicked.connect(self.stop_conversion)
    
    def load_settings(self):
        """加载设置"""
        self.output_dir_edit.setText(self.settings.value("last_output_dir"))
        self.bitrate_combo.setCurrentText(self.settings.value("bitrate"))
    
    def save_settings(self):
        """保存设置"""
        self.settings.setValue("last_output_dir", self.output_dir_edit.text())
        self.settings.setValue("bitrate", self.bitrate_combo.currentText())
    
    def select_files(self):
        """选择单个或多个文件"""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择音频文件", "", 
            "音频文件 (*.ogg *.ncm);;所有文件 (*.*)"
        )
        
        if file_paths:
            self.add_files_to_list(file_paths)
    
    def select_folder(self):
        """选择文件夹"""
        folder_path = QFileDialog.getExistingDirectory(self, "选择文件夹")
        
        if folder_path:
            # 查找文件夹中的所有 .ogg 和 .ncm 文件
            audio_files = []
            for ext in ['*.ogg', '*.ncm']:
                audio_files.extend(Path(folder_path).rglob(ext))
            
            if audio_files:
                self.add_files_to_list([str(f) for f in audio_files])
            else:
                QMessageBox.information(self, "提示", "所选文件夹中没有找到支持的音频文件")
    
    def add_files_to_list(self, file_paths):
        """添加文件到列表"""
        for file_path in file_paths:
            if file_path not in [self.file_list.item(i).text() for i in range(self.file_list.count())]:
                self.file_list.addItem(file_path)
    
    def clear_file_list(self):
        """清空文件列表"""
        self.file_list.clear()
    
    def select_output_directory(self):
        """选择输出目录"""
        output_dir = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if output_dir:
            self.output_dir_edit.setText(output_dir)
    
    def start_conversion(self):
        """开始转换"""
        # 验证输入
        if self.file_list.count() == 0:
            QMessageBox.warning(self, "警告", "请先选择要转换的文件")
            return
        
        if not self.output_dir_edit.text():
            QMessageBox.warning(self, "警告", "请选择输出目录")
            return
        
        # 创建输出目录
        try:
            os.makedirs(self.output_dir_edit.text(), exist_ok=True)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法创建输出目录: {str(e)}")
            return
        
        # 获取文件列表
        file_paths = [self.file_list.item(i).text() for i in range(self.file_list.count())]
        
        # 保存设置
        self.save_settings()
        
        # 更新UI状态
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_label.setText("正在转换...")
        self.progress_bar.setValue(0)
        
        # 启动转换线程
        self.conversion_thread = ConversionThread(
            file_paths, 
            self.output_dir_edit.text(), 
            self.bitrate_combo.currentText()
        )
        
        self.conversion_thread.progress_updated.connect(self.update_progress)
        self.conversion_thread.conversion_finished.connect(self.conversion_finished)
        self.conversion_thread.file_converted.connect(self.file_converted)
        
        self.conversion_thread.start()
    
    def stop_conversion(self):
        """停止转换"""
        if self.conversion_thread and self.conversion_thread.isRunning():
            self.conversion_thread.stop()
            self.conversion_thread.wait()
        
        self.conversion_finished(False, "转换已停止")
    
    def update_progress(self, progress, current_file):
        """更新进度"""
        self.progress_bar.setValue(progress)
        self.current_file_label.setText(current_file)
    
    def file_converted(self, file_path, success):
        """单个文件转换完成"""
        filename = os.path.basename(file_path)
        if success:
            logging.info(f"文件 {filename} 转换成功")
        else:
            logging.error(f"文件 {filename} 转换失败")
    
    def conversion_finished(self, success, message):
        """转换完成"""
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_label.setText(message)
        
        if success:
            QMessageBox.information(self, "完成", "所有文件转换完成")
            # 播放完成声音或显示通知
            self.show_notification("转换完成", "所有文件已成功转换")
        else:
            QMessageBox.warning(self, "完成", "转换被停止")
    
    def show_notification(self, title, message):
        """显示通知"""
        # 这里可以添加系统通知或声音提示
        pass
    
    # 拖拽功能
    def dragEnterEvent(self, event: QDragEnterEvent):
        """拖拽进入事件"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """拖拽释放事件"""
        urls = event.mimeData().urls()
        file_paths = []
        
        for url in urls:
            if url.isLocalFile():
                file_path = url.toLocalFile()
                if file_path.lower().endswith(('.ogg', '.ncm')):
                    file_paths.append(file_path)
        
        if file_paths:
            self.add_files_to_list(file_paths)
        else:
            QMessageBox.warning(self, "警告", "只支持 .ogg 和 .ncm 格式的文件")
    
    def closeEvent(self, event):
        """关闭事件"""
        if self.conversion_thread and self.conversion_thread.isRunning():
            reply = QMessageBox.question(
                self, "确认退出", 
                "转换正在进行中，确定要退出吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.conversion_thread.stop()
                self.conversion_thread.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    # 设置应用程序信息
    app.setApplicationName("音乐格式转换器")
    app.setApplicationVersion("1.0.0")
    
    # 创建主窗口
    window = MusicConverterApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()