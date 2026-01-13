"""
导航流程模块
负责处理页面导航流程：电子采购 -> 我的流程 -> 待办流程
"""
from typing import Optional
from playwright.sync_api import Page
from modules.browser_manager import BrowserManager
from modules.logger import Logger


class NavigationHelper:
    """导航助手"""

    def __init__(self, browser_manager: BrowserManager, logger: Logger):
        """
        初始化导航助手

        Args:
            browser_manager: 浏览器管理器
            logger: 日志管理器
        """
        self.browser_manager = browser_manager
        self.logger = logger

    def navigate_to_electronic_purchase(self, main_page: Page) -> Page:
        """
        导航到电子采购页面

        Args:
            main_page: 主页面

        Returns:
            新打开的电子采购页面
        """
        self.logger.info("正在点击 '电子采购' 链接...")

        # 查找并点击"电子采购"链接
        # 这里使用文本选择器，可能需要根据实际页面结构调整
        electronic_purchase = main_page.get_by_text("电子采购")
        electronic_purchase.click()

        # 等待新页面打开
        self.logger.info("等待电子采购页面打开...")
        new_page = self.browser_manager.wait_for_new_page(timeout=30000)
        new_page.wait_for_load_state("networkidle", timeout=60000)

        self.logger.info(f"已进入电子采购页面: {new_page.url}")
        return new_page

    def navigate_to_my_processes(self, page: Page):
        """
        导航到我的流程

        Args:
            page: 当前页面
        """
        self.logger.info("正在点击 '我的流程' 链接...")

        # 查找并点击"我的流程"链接
        # 假设在左侧菜单栏中
        my_processes = page.get_by_text("我的流程")
        my_processes.click()

        # 等待页面加载完成
        page.wait_for_load_state("networkidle", timeout=60000)

        self.logger.info("已进入我的流程页面")

    def navigate_to_pending_processes(self, page: Page):
        """
        导航到待办流程标签页

        Args:
            page: 当前页面
        """
        self.logger.info("正在点击 '待办流程' 标签...")

        # 查找并点击"待办流程"标签
        # 假设在页面顶部的标签栏中
        pending_processes = page.get_by_text("待办流程")
        pending_processes.click()

        # 等待列表加载完成
        page.wait_for_load_state("networkidle", timeout=60000)

        self.logger.info("已进入待办流程页面")

    def full_navigation(self, main_page: Page) -> Page:
        """
        执行完整的导航流程

        Args:
            main_page: 主页面

        Returns:
            待办流程页面
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行导航流程...")

        # 步骤 1: 点击电子采购
        purchase_page = self.navigate_to_electronic_purchase(main_page)

        # 步骤 2: 点击我的流程
        self.navigate_to_my_processes(purchase_page)

        # 步骤 3: 点击待办流程
        self.navigate_to_pending_processes(purchase_page)

        self.logger.info("导航流程完成！")
        self.logger.info("=" * 50)

        return purchase_page

    def refresh_page(self, page: Page):
        """
        刷新当前页面

        Args:
            page: 要刷新的页面
        """
        self.logger.info("正在刷新页面...")
        page.reload(wait_until="networkidle", timeout=60000)
        self.logger.info("页面刷新完成")

    def click_process_button(self, page: Page, row_index: int = 0) -> Optional[Page]:
        """
        点击"处理"按钮进入详情页

        Args:
            page: 当前页面
            row_index: 行索引，默认为第一行

        Returns:
            新打开的详情页，如果失败则返回 None
        """
        try:
            self.logger.info(f"正在点击第 {row_index + 1} 行的 '处理' 按钮...")

            # 查找"处理"按钮
            # 假设在表格的每一行中都有一个"处理"按钮
            process_buttons = page.get_by_text("处理").all()

            if row_index >= len(process_buttons):
                self.logger.warning(f"第 {row_index + 1} 行不存在 '处理' 按钮")
                return None

            process_button = process_buttons[row_index]
            process_button.click()

            # 等待新页面打开
            self.logger.info("等待详情页打开...")
            detail_page = self.browser_manager.wait_for_new_page(timeout=30000)
            detail_page.wait_for_load_state("networkidle", timeout=60000)

            self.logger.info(f"已进入详情页: {detail_page.url}")
            return detail_page

        except Exception as e:
            self.logger.error(f"点击处理按钮失败: {e}")
            return None
