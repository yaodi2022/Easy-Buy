"""
浏览器管理模块
负责初始化和管理 Playwright 浏览器，处理 Windows 身份验证
"""
from typing import Optional
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from modules.logger import Logger
from modules.config_manager import ConfigManager


class BrowserManager:
    """浏览器管理器"""

    def __init__(self, config: ConfigManager, logger: Logger):
        """
        初始化浏览器管理器

        Args:
            config: 配置管理器
            logger: 日志管理器
        """
        self.config = config
        self.logger = logger
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.main_page: Optional[Page] = None

    def start(self):
        """启动浏览器并创建带认证的 context"""
        self.logger.info("正在启动 Playwright...")
        self.playwright = sync_playwright().start()

        self.logger.info("正在启动 Edge 浏览器...")
        self.browser = self.playwright.chromium.launch(
            channel="msedge",
            headless=False,
            args=[
                "--start-maximized",
                "--disable-blink-features=AutomationControlled"
            ]
        )

        self.logger.info("正在创建浏览器上下文（带 Windows 身份验证）...")
        self.context = self.browser.new_context(
            http_credentials={
                "username": self.config.account,
                "password": self.config.password
            },
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN"
        )

        self.logger.info("浏览器启动成功！")

    def new_page(self, url: Optional[str] = None) -> Page:
        """
        创建新页面

        Args:
            url: 要访问的 URL，如果为 None 则不访问任何页面

        Returns:
            新创建的页面对象
        """
        if not self.context:
            raise RuntimeError("浏览器上下文未初始化，请先调用 start()")

        page = self.context.new_page()

        if url:
            self.logger.info(f"正在访问: {url}")
            page.goto(url)
            page.wait_for_load_state("networkidle", timeout=60000)

        return page

    def wait_for_new_page(self, timeout: int = 30000) -> Page:
        """
        等待新页面打开

        Args:
            timeout: 超时时间（毫秒）

        Returns:
            新打开的页面对象
        """
        if not self.context:
            raise RuntimeError("浏览器上下文未初始化")

        self.logger.info("等待新页面打开...")
        with self.context.expect_page(timeout=timeout) as page_info:
            new_page = page_info.value
            self.logger.info(f"检测到新页面: {new_page.url}")
            return new_page

    def get_all_pages(self) -> list[Page]:
        """
        获取所有打开的页面

        Returns:
            页面对象列表
        """
        if not self.context:
            return []
        return self.context.pages

    def close_page(self, page: Page):
        """
        关闭指定页面

        Args:
            page: 要关闭的页面对象
        """
        try:
            self.logger.info(f"正在关闭页面: {page.url}")
            page.close()
        except Exception as e:
            self.logger.error(f"关闭页面失败: {e}")

    def close(self):
        """关闭浏览器"""
        try:
            if self.context:
                self.logger.info("正在关闭浏览器上下文...")
                self.context.close()
            if self.browser:
                self.logger.info("正在关闭浏览器...")
                self.browser.close()
            if self.playwright:
                self.logger.info("正在停止 Playwright...")
                self.playwright.stop()
            self.logger.info("浏览器已关闭")
        except Exception as e:
            self.logger.error(f"关闭浏览器时出错: {e}")

    def __enter__(self):
        """支持 with 语句"""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """支持 with 语句"""
        self.close()
