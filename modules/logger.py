"""
日志模块
统一管理日志输出，支持同时输出到控制台和 GUI
"""
import sys
import threading
from datetime import datetime
from typing import Optional, Callable


class Logger:
    """日志管理器"""

    def __init__(self, gui_callback: Optional[Callable[[str], None]] = None):
        """
        初始化日志管理器

        Args:
            gui_callback: GUI 回调函数，用于将日志输出到 GUI 文本框
        """
        self.gui_callback = gui_callback
        self._lock = threading.Lock()

    def _format_message(self, level: str, message: str) -> str:
        """
        格式化日志消息

        Args:
            level: 日志级别
            message: 日志消息

        Returns:
            格式化后的日志消息
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"[{timestamp}] [{level}] {message}"

    def _output(self, level: str, message: str):
        """
        输出日志

        Args:
            level: 日志级别
            message: 日志消息
        """
        formatted_msg = self._format_message(level, message)

        # 输出到控制台
        print(formatted_msg)
        sys.stdout.flush()

        # 输出到 GUI（如果有回调函数）
        if self.gui_callback:
            try:
                # 使用线程锁确保线程安全
                with self._lock:
                    self.gui_callback(formatted_msg)
            except Exception as e:
                # 如果 GUI 回调失败，不影响主程序运行
                print(f"[ERROR] GUI 日志输出失败: {e}")

    def info(self, message: str):
        """
        输出 INFO 级别日志

        Args:
            message: 日志消息
        """
        self._output("INFO", message)

    def warning(self, message: str):
        """
        输出 WARNING 级别日志

        Args:
            message: 日志消息
        """
        self._output("WARNING", message)

    def error(self, message: str):
        """
        输出 ERROR 级别日志

        Args:
            message: 日志消息
        """
        self._output("ERROR", message)

    def debug(self, message: str):
        """
        输出 DEBUG 级别日志

        Args:
            message: 日志消息
        """
        self._output("DEBUG", message)

    def set_gui_callback(self, callback: Callable[[str], None]):
        """
        设置 GUI 回调函数

        Args:
            callback: GUI 回调函数
        """
        self.gui_callback = callback
