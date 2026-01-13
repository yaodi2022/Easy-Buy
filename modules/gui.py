"""
GUI 界面模块
使用 tkinter 创建用户界面
"""
import tkinter as tk
from tkinter import ttk, scrolledtext
from datetime import datetime
from typing import Optional, Callable
from modules.logger import Logger


class EasyBuyGUI:
    """Easy-Buy 自动化采购助手 GUI"""

    def __init__(self, on_start_callback: Callable[[datetime], None], on_stop_callback: Callable[[], None]):
        """
        初始化 GUI

        Args:
            on_start_callback: 开始运行时的回调函数
            on_stop_callback: 停止运行时的回调函数
        """
        self.on_start_callback = on_start_callback
        self.on_stop_callback = on_stop_callback
        self.running = False
        self.logger: Optional[Logger] = None

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("Easy-Buy 自动化采购助手 (CDP接管模式)")
        self.root.geometry("800x600")
        self.root.resizable(True, True)

        # 设置窗口图标（可选）
        try:
            # self.root.iconbitmap("icon.ico")
            pass
        except:
            pass

        self.setup_ui()

    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)

        # 标题
        title_label = ttk.Label(
            main_frame,
            text="Easy-Buy 自动化采购助手",
            font=("Microsoft YaHei", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20), sticky=tk.W)

        # 使用说明
        info_label = ttk.Label(
            main_frame,
            text="使用说明：请先使用调试模式启动 Edge (msedge.exe --remote-debugging-port=9222)，"
                 "手动登录内网系统并停留在待办流程页面，然后点击开始运行。",
            font=("Microsoft YaHei", 9),
            foreground="blue"
        )
        info_label.grid(row=0, column=0, columnspan=2, pady=(0, 10), sticky=tk.W)

        # 日期输入区域
        date_frame = ttk.LabelFrame(main_frame, text="筛选条件", padding="10")
        date_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))

        # 起始日期标签
        date_label = ttk.Label(date_frame, text="起始日期:")
        date_label.grid(row=0, column=0, padx=(0, 10), sticky=tk.W)

        # 起始日期输入框
        self.date_entry = ttk.Entry(date_frame, width=15)
        self.date_entry.grid(row=0, column=1, padx=(0, 10), sticky=tk.W)

        # 设置默认日期为今天
        today = datetime.now().strftime("%Y-%m-%d")
        self.date_entry.insert(0, today)

        # 日期格式提示
        date_hint = ttk.Label(date_frame, text="(格式: YYYY-MM-DD)")
        date_hint.grid(row=0, column=2, sticky=tk.W)

        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=(0, 10), sticky=tk.W)

        # 开始运行按钮
        self.start_button = ttk.Button(
            button_frame,
            text="开始运行",
            command=self.on_start_clicked,
            width=15
        )
        self.start_button.grid(row=0, column=0, padx=(0, 10))

        # 停止运行按钮
        self.stop_button = ttk.Button(
            button_frame,
            text="停止运行",
            command=self.on_stop_clicked,
            width=15,
            state=tk.DISABLED
        )
        self.stop_button.grid(row=0, column=1, padx=(0, 10))

        # 清空日志按钮
        self.clear_button = ttk.Button(
            button_frame,
            text="清空日志",
            command=self.clear_log,
            width=15
        )
        self.clear_button.grid(row=0, column=2)

        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding="10")
        log_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 日志文本框（带垂直滚动条）
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=("Consolas", 9),
            state=tk.DISABLED,
            height=20
        )
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置日志文本框网格权重
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        # 配置日志文本框标签样式
        self.log_text.tag_config("INFO", foreground="black")
        self.log_text.tag_config("WARNING", foreground="#FF8C00")  # 深橙色
        self.log_text.tag_config("ERROR", foreground="red")
        self.log_text.tag_config("DEBUG", foreground="gray")
        self.log_text.tag_config("SUCCESS", foreground="green")

        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

    def on_start_clicked(self):
        """开始运行按钮点击事件"""
        if self.running:
            return

        date_str = self.date_entry.get().strip()
        if not date_str:
            self.log_message("ERROR", "请输入起始日期")
            return

        try:
            start_date = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            self.log_message("ERROR", f"日期格式错误: {date_str}，请使用 YYYY-MM-DD 格式")
            return

        self.running = True
        self.set_running_state(True)
        self.log_message("INFO", f"开始运行，起始日期: {date_str}")

        # 调用回调函数
        if self.on_start_callback:
            self.on_start_callback(start_date)

    def on_stop_clicked(self):
        """停止运行按钮点击事件"""
        if not self.running:
            return

        self.running = False
        self.set_running_state(False)
        self.log_message("INFO", "正在停止...")

        # 调用回调函数
        if self.on_stop_callback:
            self.on_stop_callback()

    def set_running_state(self, running: bool):
        """
        设置运行状态

        Args:
            running: 是否正在运行
        """
        if running:
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.date_entry.config(state=tk.DISABLED)
            self.status_var.set("运行中...")
        else:
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.date_entry.config(state=tk.NORMAL)
            self.status_var.set("已停止")

    def log_message(self, level_or_message: str, message: Optional[str] = None):
        """
        输出日志到文本框（带时间戳）
        支持两种调用方式：
        1. log_message(level, message) - 两个参数
        2. log_message(formatted_message) - 一个参数（格式化后的消息）

        Args:
            level_or_message: 日志级别 或 格式化后的消息字符串
            message: 日志消息（可选）
        """
        # 判断调用方式
        if message is None:
            # 单参数调用：直接使用传入的格式化消息
            formatted_message = level_or_message
            # 从格式化消息中提取日志级别
            level = "INFO"
            if "[ERROR]" in formatted_message:
                level = "ERROR"
            elif "[WARNING]" in formatted_message:
                level = "WARNING"
            elif "[DEBUG]" in formatted_message:
                level = "DEBUG"
            elif "[SUCCESS]" in formatted_message:
                level = "SUCCESS"
        else:
            # 双参数调用：格式化消息
            level = level_or_message
            # 格式化消息 - 使用短时间格式 [HH:MM:SS]
            timestamp = datetime.now().strftime("%H:%M:%S")
            formatted_message = f"[{timestamp}] [{level}] {message}\n"

        # 启用文本框
        self.log_text.config(state=tk.NORMAL)

        # 插入消息
        self.log_text.insert(tk.END, formatted_message, level)

        # 滚动到底部
        self.log_text.see(tk.END)

        # 禁用文本框
        self.log_text.config(state=tk.DISABLED)

        # 同时输出到控制台
        print(formatted_message, end="")

    def clear_log(self):
        """清空日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.log_message("INFO", "日志已清空")

    def set_logger(self, logger: Logger):
        """
        设置日志管理器

        Args:
            logger: 日志管理器
        """
        self.logger = logger
        # 设置 GUI 回调
        self.logger.set_gui_callback(self.log_message)

    def run(self):
        """运行 GUI 主循环"""
        self.root.mainloop()

    def stop(self):
        """停止 GUI"""
        self.running = False
        self.root.quit()
