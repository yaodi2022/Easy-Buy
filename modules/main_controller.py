"""
主控制器模块
协调各模块，实现主循环和定时刷新逻辑（CDP接管模式）
"""
import threading
import time
from datetime import datetime
from typing import Optional
from playwright.sync_api import Page

from modules.logger import Logger
from modules.browser_manager import BrowserManager
from modules.navigation_helper import NavigationHelper
from modules.data_scraper import DataScraper
from modules.data_exporter import DataExporter
from modules.gui import EasyBuyGUI


class MainController:
    """主控制器 - CDP接管模式"""

    # 刷新间隔（秒）- 10 分钟
    REFRESH_INTERVAL = 600

    def __init__(self):
        """初始化主控制器"""
        # 初始化日志管理器
        self.logger = Logger()
        self.logger.info("=" * 60)
        self.logger.info("Easy-Buy 自动化采购助手启动中 (CDP接管模式)...")
        self.logger.info("=" * 60)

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

        # 断开浏览器连接（不关闭浏览器）
        if self.browser_manager:
            self.browser_manager.disconnect()
            self.browser_manager = None

        self.logger.info("主控制器已停止")

    def main_loop(self):
        """主循环"""
        self.logger.info("主循环开始")

        try:
            # 步骤 1: 通过 CDP 连接浏览器
            self._connect_browser()

            # 步骤 2: 检查页面状态
            self._check_page_status()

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

    def _connect_browser(self):
        """通过 CDP 连接浏览器"""
        self.logger.info("正在通过 CDP 连接浏览器...")
        self.browser_manager = BrowserManager(self.logger)
        self.browser_manager.connect()

        # 巡检并锁定目标 IP 页面
        if not self.browser_manager.inspect_and_lock_target_page():
            self.logger.error("无法锁定目标页面，程序无法继续运行")
            raise RuntimeError("未找到目标 IP 页面，请在 Edge 中打开 http://190.1.10.162:8889/")

        # 获取主页面
        self.main_page = self.browser_manager.get_main_page()
        self.logger.info("浏览器连接完成")

    def _check_page_status(self):
        """检查页面状态，确保在待办流程页面"""
        self.logger.info("正在检查页面状态...")

        url = self.main_page.url
        title = self.main_page.title()

        self.logger.info(f"当前页面 URL: {url}")
        self.logger.info(f"当前页面标题: {title}")

        # 检查页面是否包含"待办流程"或"列表"相关元素
        try:
            # 尝试查找待办流程相关元素
            has_pending = self.main_page.get_by_text("待办流程").count() > 0
            has_list = self.main_page.get_by_text("列表").count() > 0

            if has_pending:
                self.logger.info("✓ 检测到'待办流程'元素，页面状态正常")
                self.pending_page = self.main_page
            elif has_list:
                self.logger.warning("检测到'列表'元素，但未找到'待办流程'")
                self.logger.info("请确保浏览器停留在待办流程页面")
                self.pending_page = self.main_page
            else:
                self.logger.error("未找到'待办流程'或'列表'相关元素")
                self.logger.info("请确保浏览器停留在待办流程页面")
                self.logger.info("程序将继续尝试处理，但可能无法正常工作")
                self.pending_page = self.main_page

        except Exception as e:
            self.logger.warning(f"检查页面状态时出错: {e}")
            self.logger.info("INFO", "请确保浏览器停留在待办流程页面")
            self.pending_page = self.main_page

    def _refresh_and_process(self):
        """刷新并处理待办流程（即时处理模式）"""
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info(f"开始处理待办流程 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info("=" * 60)

        # 每次循环开始前重新巡检锁定目标页面（防止页面刷新导致 page 对象失效）
        self.logger.info("正在重新巡检锁定目标页面...")
        if not self.browser_manager.inspect_and_lock_target_page():
            self.logger.warning("未找到目标页面，跳过本次处理")
            return
        
        # 更新主页面对象引用
        self.main_page = self.browser_manager.get_main_page()
        if not self.main_page:
            self.logger.warning("主页面对象为空，跳过本次处理")
            return

        # 检查是否已跳转到登录页（登录过期检测）
        current_url = self.main_page.url
        if "login" in current_url.lower() or "登录" in self.main_page.title():
            self.logger.warning("[提示] 登录已过期，请手动在浏览器中完成登录并回到待办页")
            self.logger.info("程序暂停处理，等待用户手动登录...")
            return

        # 点击查询按钮刷新数据
        self.logger.info("正在点击查询按钮更新数据...")
        query_success = self._click_query_button()
        
        if not query_success:
            self.logger.warning("点击查询按钮失败，尝试直接获取数据...")
        else:
            self.logger.info("✓ 查询按钮点击成功")

        # 等待数据加载完成
        self.logger.info("等待数据加载完成...")
        try:
            self.main_page.wait_for_load_state("networkidle", timeout=30000)
            self.logger.info("✓ 数据加载完成")
        except Exception as e:
            self.logger.warning(f"等待数据加载超时: {e}")

        # 即时处理模式：直接遍历表格，发现符合条件的立即处理
        self.logger.info("开始即时处理模式：发现一行、处理一行")
        self.logger.info(f"筛选条件 - 起始日期: {self.start_date.strftime('%Y-%m-%d')}")
        
        processed_count = 0
        processed_count = self._process_table_instant_mode(self.main_page, self.start_date)
        
        self.logger.info(f"处理完成，共处理 {processed_count} 条待办流程")

    def _click_query_button(self) -> bool:
        """
        点击查询按钮更新数据
        
        按优先级查找以下按钮：
        1. "查询" 按钮
        2. "刷新" 按钮
        3. "待办流程" 菜单
        
        Returns:
            bool: 成功点击返回 True，失败返回 False
        """
        query_selectors = [
            # 查询按钮 - 优先级最高
            "text=查询",
            "button:has-text('查询')",
            "input[type='button'][value='查询']",
            "input[type='submit'][value='查询']",
            # 刷新按钮
            "text=刷新",
            "button:has-text('刷新')",
            "input[type='button'][value='刷新']",
            "img[alt*='刷新']",
            "img[title*='刷新']",
            # 待办流程菜单
            "text=待办流程",
            "a:has-text('待办流程')",
            "li:has-text('待办流程')"
        ]
        
        for selector in query_selectors:
            try:
                # 检查元素是否存在
                element = self.main_page.locator(selector)
                if element.count() > 0:
                    self.logger.info(f"找到查询按钮: {selector}")
                    element.first.click()
                    return True
            except Exception as e:
                # 继续尝试下一个选择器
                continue
        
        self.logger.warning("未找到查询按钮（查询/刷新/待办流程）")
        return False

    def _process_table_instant_mode(self, page: Page, start_date: datetime) -> int:
        """
        即时处理模式：遍历表格，发现符合条件的行立即处理
        
        Args:
            page: 待办流程页面
            start_date: 起始日期
            
        Returns:
            处理成功的数量
        """
        processed_count = 0
        
        try:
            # 等待表格内容渲染
            self.logger.info("等待表格内容渲染...")
            try:
                page.wait_for_selector("table td", timeout=30000)
                self.logger.info("✓ 表格内容已渲染")
            except Exception as e:
                self.logger.warning(f"等待表格内容渲染超时: {e}")
                return 0
            
            # 递归扫描所有 Frame，查找包含数据的表格
            self.logger.info("开始深度扫描所有 Frame...")
            table_page, table_info = self.scraper._find_table_in_frames(page)
            
            if table_page is None:
                self.logger.error("在所有 Frame 中均未找到包含数据的表格")
                return 0
            
            self.logger.info(f"✓ 找到表格: {table_info}")
            
            # 获取表格的所有行
            rows = table_page.locator("table tbody tr").all()
            if len(rows) == 0:
                rows = table_page.locator("table tr").all()
                if len(rows) == 0:
                    self.logger.warning("未找到任何表格行")
                    return 0
            
            self.logger.info(f"找到 {len(rows)} 行表格数据")
            
            # 固定列索引
            STEP_COL_INDEX = 4  # 处理步骤列
            DATE_COL_INDEX = 5  # 到达日期列
            
            # 从第二行开始处理数据（跳过表头）
            data_start_row = 1
            
            for idx in range(data_start_row, len(rows)):
                if not self.running:
                    self.logger.info("收到停止信号，停止处理")
                    break
                
                row = rows[idx]
                try:
                    # 获取该行的所有单元格
                    cells = row.locator("td").all()
                    num_cells = len(cells)
                    
                    if num_cells == 0:
                        continue
                    
                    # 提取处理步骤
                    step_text = ""
                    if STEP_COL_INDEX < num_cells:
                        step_cell = cells[STEP_COL_INDEX]
                        step_text = step_cell.inner_text().strip()
                    else:
                        continue
                    
                    # 提取到达日期
                    date_text = ""
                    if DATE_COL_INDEX < num_cells:
                        date_cell = cells[DATE_COL_INDEX]
                        date_text = date_cell.inner_text().strip()
                    else:
                        continue
                    
                    # 健壮性过滤：只有当字符串包含 - 或 : 时才尝试进行日期转换
                    if "-" not in date_text and ":" not in date_text:
                        continue
                    
                    # 解析日期
                    arrival_date = self.scraper.parse_date(date_text)
                    if not arrival_date:
                        continue
                    
                    # 将到达日期转换为纯日期（去除时间部分）
                    arrival_date_only = arrival_date.replace(hour=0, minute=0, second=0, microsecond=0)
                    start_date_only = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
                    
                    # 检查处理步骤是否符合条件
                    step_match = step_text in self.scraper.TARGET_STEPS
                    
                    # 检查日期是否符合条件
                    date_match = arrival_date_only >= start_date_only
                    
                    # 如果符合条件，立即处理
                    if step_match and date_match:
                        self.logger.info(f"✓ 第 {idx + 1} 行符合条件: {step_text}, {date_text}")
                        self.logger.info(f"正在处理第 {idx + 1} 行: {step_text}")
                        
                        # 重新获取该行的元素（确保元素是最新的）
                        rows = table_page.locator("table tbody tr").all()
                        if len(rows) == 0:
                            rows = table_page.locator("table tr").all()
                        
                        if idx >= len(rows):
                            self.logger.warning(f"第 {idx + 1} 行不存在（DOM已变化）")
                            continue
                        
                        # 获取目标行
                        target_row = rows[idx]
                        
                        # 动态重新定位该行内的"处理"链接
                        process_link = target_row.locator("text=处理")
                        
                        # 使用 expect_popup 捕获弹出窗口
                        with table_page.expect_popup() as popup_info:
                            process_link.click()
                        
                        # 获取新打开的弹出窗口
                        detail_page = popup_info.value
                        self.logger.info(f"✓ 检测到弹出详情窗口")
                        
                        # 等待详情页加载完成
                        detail_page.wait_for_load_state("networkidle", timeout=60000)
                        self.logger.info(f"✓ 已进入详情页")
                        
                        # 抓取详情页数据
                        data = self.scraper.scrape_detail_page(detail_page)
                        
                        if data:
                            self.logger.info(f"✓ 成功抓取申请单: {data.get('申请单号', 'N/A')}")
                            
                            # 格式化数据
                            formatted_data = self.scraper.format_data_for_export(data)
                            
                            # 导出到 Excel
                            self.exporter.export_single(formatted_data)
                            self.logger.info("✓ 数据已保存到 Excel")
                            processed_count += 1
                        else:
                            self.logger.warning("抓取详情页数据失败")
                        
                        # 关闭详情页
                        self.browser_manager.close_page(detail_page)
                        
                        # 等待列表页重新加载
                        time.sleep(0.5)
                        
                        # 重新获取表格行（DOM可能已变化）
                        rows = table_page.locator("table tbody tr").all()
                        if len(rows) == 0:
                            rows = table_page.locator("table tr").all()
                
                except Exception as e:
                    self.logger.error(f"处理第 {idx + 1} 行时出错: {e}")
                    continue
        
        except Exception as e:
            self.logger.error(f"即时处理失败: {e}")
        
        return processed_count

    def _click_process_button(self, page: Page, row_index: int = 0) -> Optional[Page]:
        """
        点击"处理"按钮进入详情页（已废弃，由即时处理模式替代）

        Args:
            page: 当前页面
            row_index: 行索引，默认为第一行

        Returns:
            新打开的详情页，如果失败则返回 None
        """
        self.logger.warning("_click_process_button 方法已废弃，请使用 _process_table_instant_mode")
        try:
            self.logger.info(f"[操作] 正在尝试点击第 {row_index + 1} 行的处理链接...")

            # 获取表格所有行
            rows = page.locator("tr").all()
            
            if row_index >= len(rows):
                self.logger.warning(f"第 {row_index + 1} 行不存在")
                return None

            # 获取目标行
            target_row = rows[row_index]
            
            # 获取该行的所有单元格
            cells = target_row.locator("td").all()
            
            if len(cells) < 7:
                self.logger.warning(f"第 {row_index + 1} 行的单元格数量不足，无法找到处理按钮")
                return None

            # 使用 expect_popup 捕获弹出窗口
            self.logger.info(f"[等待] 准备捕获弹出窗口...")
            
            with page.expect_popup() as popup_info:
                # 点击第 7 个单元格（索引 6）中的"处理"链接
                # 使用精确选择器：td.A a:has-text('处理')
                cells[6].locator("a").click()
            
            # 获取新打开的弹出窗口
            detail_page = popup_info.value
            self.logger.info(f"[成功] 检测到弹出详情窗口，开始切换上下文")
            
            # 等待详情页加载完成
            detail_page.wait_for_load_state("networkidle", timeout=60000)
            self.logger.info(f"[完成] 已进入详情页: {detail_page.url}")
            
            return detail_page

        except Exception as e:
            self.logger.error(f"点击处理按钮失败: {e}")
            return None

    def _wait_for_next_refresh(self):
        """等待下一次刷新"""
        if not self.running:
            return

        # 计算下次刷新时间
        next_refresh_time = datetime.now().timestamp() + self.REFRESH_INTERVAL
        next_refresh_datetime = datetime.fromtimestamp(next_refresh_time)

        self.logger.info(f"下次刷新时间: {next_refresh_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info(f"进入 {self.REFRESH_INTERVAL // 60} 分钟倒计时...")

        # 等待
        while self.running and time.time() < next_refresh_time:
            time.sleep(1)

    def run(self):
        """运行程序"""
        self.logger.info("启动 GUI...")
        self.gui.run()
