"""
主控制器模块
协调各模块，实现主循环和定时刷新逻辑
"""
import threading
import time
from datetime import datetime
from typing import Optional
from playwright.sync_api import Page

from modules.config_manager import ConfigManager
from modules.logger import Logger
from modules.browser_manager import BrowserManager
from modules.navigation_helper import NavigationHelper
from modules.data_scraper import DataScraper
from modules.data_exporter import DataExporter
from modules.gui import EasyBuyGUI


class MainController:
    """主控制器"""

    # 刷新间隔（秒）- 10 分钟
    REFRESH_INTERVAL = 600

    def __init__(self):
        """初始化主控制器"""
        # 初始化配置管理器
        self.logger = Logger()
        self.logger.info("=" * 60)
        self.logger.info("Easy-Buy 自动化采购助手启动中...")
        self.logger.info("=" * 60)

        self.config = ConfigManager()
        self.logger.info(f"配置加载成功: {self.config}")

        # 初始化各模块
        self.browser_manager: Optional[BrowserManager] = None
        self.navigator: Optional[NavigationHelper] = None
        self.scraper = DataScraper(self.logger)
        self.exporter = DataExporter(self.logger)

        # 运行状态
        self.running = False
        self.main_page: Optional[Page] = None
        self.pending_page: Optional[Page] = None

        # 工作线程
        self.worker_thread: Optional[threading.Thread] = None

        # 创建 GUI
        self.gui = EasyBuyGUI(
            on_start_callback=self.start,
            on_stop_callback=self.stop
        )
        self.gui.set_logger(self.logger)

        self.logger.info("主控制器初始化完成")

    def start(self, start_date: datetime):
        """
        开始运行

        Args:
            start_date: 起始日期
        """
        if self.running:
            self.logger.warning("程序已在运行中")
            return

        self.running = True
        self.start_date = start_date

        # 在新线程中运行主循环
        self.worker_thread = threading.Thread(target=self.main_loop, daemon=True)
        self.worker_thread.start()

    def stop(self):
        """停止运行"""
        if not self.running:
            return

        self.logger.info("正在停止主控制器...")
        self.running = False

        # 等待工作线程结束
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=5)

        # 关闭浏览器
        if self.browser_manager:
            self.browser_manager.close()
            self.browser_manager = None

        self.logger.info("主控制器已停止")

    def main_loop(self):
        """主循环"""
        self.logger.info("主循环开始")

        try:
            # 步骤 1: 启动浏览器
            self._initialize_browser()

            # 步骤 2: 导航到待办流程页面
            self._navigate_to_pending_page()

            # 步骤 3: 主循环 - 定时刷新并处理数据
            while self.running:
                try:
                    # 刷新待办列表
                    self._refresh_and_process()

                    # 等待下一次刷新
                    self._wait_for_next_refresh()

                except Exception as e:
                    self.logger.error(f"处理过程中出错: {e}")
                    self.logger.info("等待 30 秒后重试...")
                    time.sleep(30)

        except Exception as e:
            self.logger.error(f"主循环出错: {e}")
            self.logger.info("程序已停止")
            self.gui.set_running_state(False)
            self.running = False

    def _initialize_browser(self):
        """初始化浏览器"""
        self.logger.info("正在初始化浏览器...")
        self.browser_manager = BrowserManager(self.config, self.logger)
        self.browser_manager.start()

        # 访问基础 URL
        self.main_page = self.browser_manager.new_page(self.config.base_url)
        self.logger.info("浏览器初始化完成")

    def _navigate_to_pending_page(self):
        """导航到待办流程页面"""
        self.logger.info("正在导航到待办流程页面...")
        self.navigator = NavigationHelper(self.browser_manager, self.logger)
        self.pending_page = self.navigator.full_navigation(self.main_page)
        self.logger.info("导航完成")

    def _refresh_and_process(self):
        """刷新并处理待办流程"""
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info(f"开始处理待办流程 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info("=" * 60)

        # 刷新页面
        self.navigator.refresh_page(self.pending_page)

        # 获取符合条件的待办流程
        pending_items = self.scraper.get_pending_items(self.pending_page, self.start_date)

        if not pending_items:
            self.logger.info("没有符合条件的待办流程")
            return

        self.logger.info(f"找到 {len(pending_items)} 条待办流程，开始处理...")

        # 处理每一条待办流程
        processed_count = 0
        for item in pending_items:
            if not self.running:
                self.logger.info("收到停止信号，停止处理")
                break

            try:
                # 点击处理按钮进入详情页
                detail_page = self.navigator.click_process_button(
                    self.pending_page,
                    row_index=item["index"]
                )

                if not detail_page:
                    self.logger.warning(f"无法打开第 {item['index'] + 1} 行的详情页")
                    continue

                # 抓取详情页数据
                data = self.scraper.scrape_detail_page(detail_page)

                if data:
                    # 格式化数据
                    formatted_data = self.scraper.format_data_for_export(data)

                    # 导出到 Excel
                    self.exporter.export_single(formatted_data)
                    processed_count += 1

                # 关闭详情页
                self.browser_manager.close_page(detail_page)

            except Exception as e:
                self.logger.error(f"处理第 {item['index'] + 1} 行时出错: {e}")
                continue

        self.logger.info(f"处理完成，共处理 {processed_count}/{len(pending_items)} 条待办流程")

    def _wait_for_next_refresh(self):
        """等待下一次刷新"""
        if not self.running:
            return

        # 计算下次刷新时间
        next_refresh_time = datetime.now().timestamp() + self.REFRESH_INTERVAL
        next_refresh_datetime = datetime.fromtimestamp(next_refresh_time)

        self.logger.info(f"下次刷新时间: {next_refresh_datetime.strftime('%Y-%m-%d %H:%M:%S')}")

        # 等待
        while self.running and time.time() < next_refresh_time:
            time.sleep(1)

    def run(self):
        """运行程序"""
        self.logger.info("启动 GUI...")
        self.gui.run()
