"""
浏览器管理模块
负责通过 CDP 接管现有 Edge 浏览器
"""
from typing import Optional
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from modules.logger import Logger


class BrowserManager:
    """浏览器管理器 - CDP 接管模式"""

    # CDP 连接地址
    CDP_URL = "http://localhost:9222"
    
    # 目标 IP 地址
    TARGET_IP = "http://190.1.10.162:8889/"

    def __init__(self, logger: Logger):
        """
        初始化浏览器管理器

        Args:
            logger: 日志管理器
        """
        self.logger = logger
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.main_page: Optional[Page] = None

    def connect(self):
        """
        通过 CDP 连接到现有 Edge 浏览器

        Raises:
            RuntimeError: 如果连接失败，提示用户使用调试模式启动 Edge
        """
        self.logger.info("正在启动 Playwright...")
        self.playwright = sync_playwright().start()

        self.logger.info(f"正在通过 CDP 连接到 Edge 浏览器 ({self.CDP_URL})...")

        try:
            # 通过 CDP 连接到现有浏览器
            self.browser = self.playwright.chromium.connect_over_cdp(self.CDP_URL)

            self.logger.info("CDP 连接成功！")

            # 获取第一个上下文
            contexts = self.browser.contexts
            if not contexts:
                raise RuntimeError("未找到浏览器上下文，请确保浏览器已正常启动")

            self.context = contexts[0]
            self.logger.info(f"获取到浏览器上下文，共有 {len(contexts)} 个上下文")

            # 遍历所有页面，查找包含目标IP的页面
            pages = self.context.pages
            if not pages:
                raise RuntimeError("未找到浏览器页面，请确保浏览器至少打开一个标签页")

            self.logger.info(f"共有 {len(pages)} 个标签页，开始查找内网系统页面...")
            
            target_page = None
            for idx, page in enumerate(pages):
                try:
                    url = page.url
                    self.logger.info(f"标签页 {idx + 1}: {url}")
                    
                    # 检查 URL 是否包含目标 IP
                    if self.TARGET_IP in url:
                        target_page = page
                        self.logger.info(f"✓ 找到目标 IP 页面 (标签页 {idx + 1})")
                        break
                except Exception as e:
                    self.logger.warning(f"检查标签页 {idx + 1} 时出错: {e}")
                    continue
            
            if target_page:
                self.main_page = target_page
                self.logger.info(f"✓ 已锁定内网系统页面: {target_page.url}")
                self.logger.info(f"页面标题: {target_page.title()}")
            else:
                self.logger.error("未发现内网系统标签页 (190.1.10.162:8889)")
                raise RuntimeError("未发现内网系统标签页，请在 Edge 浏览器中打开内网系统 (190.1.10.162:8889)")

            self.logger.info("浏览器接管成功！")

        except Exception as e:
            error_msg = (
                f"CDP 连接失败: {e}\n"
                f"请按以下步骤操作：\n"
                f"1. 使用调试模式启动 Edge 浏览器：\n"
                f"   msedge.exe --remote-debugging-port=9222\n"
                f"2. 手动登录内网系统\n"
                f"3. 确保停留在待办流程页面\n"
                f"4. 然后重新运行本程序"
            )
            self.logger.error(error_msg)
            raise RuntimeError(error_msg) from e

    def _check_intranet_environment(self):
        """
        检查当前页面是否在内网环境

        Raises:
            RuntimeError: 如果不在内网环境
        """
        url = self.main_page.url
        self.logger.info(f"检查内网环境，当前 URL: {url}")

        # 检查 URL 是否包含内网特征
        intranet_keywords = ["intranet", "boschhuayu-steering", "localhost", "127.0.0.1"]
        is_intranet = any(keyword in url.lower() for keyword in intranet_keywords)

        if not is_intranet:
            self.logger.warning("当前页面可能不在内网环境，请确保已登录内网系统")
        else:
            self.logger.info("✓ 当前页面在内网环境")

    def inspect_and_lock_target_page(self) -> bool:
        """
        巡检并锁定目标 IP 页面
        
        遍历所有标签页，查找包含目标 IP 的页面并锁定
        
        Returns:
            bool: 成功锁定返回 True，失败返回 False
        """
        self.logger.info("开始巡检锁定目标 IP 页面...")
        
        if not self.browser:
            self.logger.error("浏览器未连接")
            return False
        
        # 获取第一个上下文
        contexts = self.browser.contexts
        if not contexts:
            self.logger.error("未找到浏览器上下文")
            return False
        
        context = contexts[0]
        
        # 遍历所有标签页
        pages = context.pages
        self.logger.info(f"当前共有 {len(pages)} 个标签页")
        
        target_page = None
        
        for idx, page in enumerate(pages):
            try:
                url = page.url
                self.logger.info(f"标签页 {idx + 1}: {url}")
                
                # 检查 URL 是否包含目标 IP
                if self.TARGET_IP in url:
                    target_page = page
                    self.logger.info(f"✓ 找到目标 IP 页面 (标签页 {idx + 1})")
                    break
            except Exception as e:
                self.logger.warning(f"检查标签页 {idx + 1} 时出错: {e}")
                continue
        
        if target_page:
            # 锁定目标页面
            self.main_page = target_page
            
            # 将页面置顶
            try:
                target_page.bring_to_front()
                self.logger.info("✓ 已将目标页面置顶")
            except Exception as e:
                self.logger.warning(f"置顶页面时出错: {e}")
            
            self.logger.info(f"[成功] 已从多个标签页中精准锁定内网系统 (190.1.10.162)")
            self.logger.info(f"目标页面 URL: {target_page.url}")
            return True
        else:
            self.logger.info(f"[待命] 未发现目标 IP 页面，请在 Edge 中打开 {self.TARGET_IP}")
            self.main_page = None
            return False

    def get_main_page(self) -> Optional[Page]:
        """
        获取主页面

        Returns:
            主页面对象，如果未锁定则返回 None
        """
        return self.main_page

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

    def disconnect(self):
        """
        断开与浏览器的连接
        注意：不会关闭浏览器，只是断开 CDP 连接
        """
        try:
            if self.playwright:
                self.logger.info("正在断开 Playwright 连接...")
                self.playwright.stop()
            self.logger.info("已断开与浏览器的连接（浏览器保持运行状态）")
        except Exception as e:
            self.logger.error(f"断开连接时出错: {e}")

    def __enter__(self):
        """支持 with 语句"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """支持 with 语句"""
        self.disconnect()
