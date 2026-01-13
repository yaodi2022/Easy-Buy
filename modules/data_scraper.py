"""
数据抓取模块
负责抓取待办流程列表和详情页数据
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from playwright.sync_api import Page
from modules.logger import Logger


class DataScraper:
    """数据抓取器"""

    # 目标处理步骤
    TARGET_STEPS = ["采购员采购处理", "采购员询价处理", "采购部分配任务", "采购员确认(非招标)"]

    def __init__(self, logger: Logger):
        """
        初始化数据抓取器

        Args:
            logger: 日志管理器
        """
        self.logger = logger

    def parse_date(self, date_str: str) -> Optional[datetime]:
        """
        解析日期字符串

        Args:
            date_str: 日期字符串，支持多种格式，包括带时间的格式（如 2026-01-13 11:03）

        Returns:
            解析后的 datetime 对象，失败则返回 None
        """
        # 先清空空格和换行符
        date_str = date_str.strip()
        
        # 支持的日期格式列表（按优先级排序）
        date_formats = [
            # 带时间的格式（优先匹配）
            "%Y-%m-%d %H:%M",      # 2026-01-13 11:03
            "%Y-%m-%d %H:%M:%S",   # 2026-01-13 11:03:45
            "%Y/%m/%d %H:%M",      # 2026/01/13 11:03
            "%Y/%m/%d %H:%M:%S",   # 2026/01/13 11:03:45
            # 不带时间的格式
            "%Y-%m-%d",            # 2026-01-13
            "%Y/%m/%d",            # 2026/01/13
            "%Y年%m月%d日",        # 2026年01月13日
            "%m/%d/%Y",            # 01/13/2026
        ]

        for fmt in date_formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        self.logger.warning(f"无法解析日期: '{date_str}'")
        return None

    def get_pending_items(self, page: Page, start_date: datetime) -> List[Dict[str, Any]]:
        """
        获取符合条件的待办流程列表（即时处理模式）

        Args:
            page: 待办流程页面
            start_date: 起始日期

        Returns:
            符合条件的待办流程列表，每个元素包含索引和基本信息
        """
        self.logger.info("正在获取待办流程列表...")
        self.logger.info(f"筛选条件 - 处理步骤: {self.TARGET_STEPS}")
        self.logger.info(f"筛选条件 - 起始日期: {start_date.strftime('%Y-%m-%d')}")

        pending_items = []

        try:
            # 步骤1: 强制等待表格内容渲染（等待第一个 td 标签出现）
            self.logger.info("等待表格内容渲染...")
            try:
                # 等待任意表格中出现第一个 td 元素
                page.wait_for_selector("table td", timeout=30000)
                self.logger.info("✓ 表格内容已渲染")
            except Exception as e:
                self.logger.warning(f"等待表格内容渲染超时: {e}")
                self.logger.info("继续尝试查找表格...")

            # 步骤2: 递归扫描所有 Frame，查找包含数据的表格
            self.logger.info("开始深度扫描所有 Frame...")
            table_page, table_info = self._find_table_in_frames(page)
            
            if table_page is None:
                self.logger.error("在所有 Frame 中均未找到包含数据的表格")
                self._debug_page_structure(page)
                return pending_items

            self.logger.info(f"✓ 找到表格: {table_info}")
            
            # 步骤3: 在找到的页面中获取表格的所有行
            rows = table_page.locator("table tbody tr").all()

            if len(rows) == 0:
                # 尝试不带 tbody 的选择器
                rows = table_page.locator("table tr").all()
                if len(rows) == 0:
                    self.logger.warning("未找到任何表格行")
                    self._debug_page_structure(table_page)
                    return pending_items

            self.logger.info(f"找到 {len(rows)} 行表格数据")

            # 固定列索引（根据开发者工具截图确认）
            # 索引 1 (cells[1]): 任务名
            # 索引 2 (cells[2]): 提交者
            # 索引 3 (cells[3]): 批文日期
            # 索引 4 (cells[4]): 处理步骤（目标列：匹配那3个状态）
            # 索引 5 (cells[5]): 到达日期（目标列：用于日期过滤）
            # 索引 7 (cells[7]): 操作列（包含"过程"字样）
            STEP_COL_INDEX = 4  # 处理步骤列
            DATE_COL_INDEX = 5  # 到达日期列

            self.logger.info(f"[固定索引] 处理步骤列: cells[{STEP_COL_INDEX}]（第{STEP_COL_INDEX + 1}列）")
            self.logger.info(f"[固定索引] 到达日期列: cells[{DATE_COL_INDEX}]（第{DATE_COL_INDEX + 1}列）")

            # 连续解析失败的计数器
            consecutive_parse_failures = 0
            MAX_CONSECUTIVE_FAILURES = 5

            # 第二步：从第二行开始处理数据（跳过表头/第一行）
            data_start_row = 1  # 从第二行开始
            self.logger.info(f"开始从第 {data_start_row + 1} 行处理数据（跳过第一行）")

            for idx in range(data_start_row, len(rows)):
                row = rows[idx]
                try:
                    # 获取该行的所有单元格
                    cells = row.locator("td").all()
                    num_cells = len(cells)
                    
                    if num_cells == 0:
                        continue
                    
                    # 提取处理步骤（固定索引 4）
                    step_text = ""
                    if STEP_COL_INDEX < num_cells:
                        step_cell = cells[STEP_COL_INDEX]
                        step_text = step_cell.inner_text().strip()
                    else:
                        self.logger.warning(f"第 {idx + 1} 行列数不足，无法获取处理步骤")
                        consecutive_parse_failures += 1
                        if consecutive_parse_failures >= MAX_CONSECUTIVE_FAILURES:
                            self.logger.error(f"连续 {MAX_CONSECUTIVE_FAILURES} 行解析失败，停止当前循环")
                            break
                        continue
                    
                    # 提取到达日期（固定索引 5）
                    date_text = ""
                    if DATE_COL_INDEX < num_cells:
                        date_cell = cells[DATE_COL_INDEX]
                        date_text = date_cell.inner_text().strip()
                    else:
                        self.logger.warning(f"第 {idx + 1} 行列数不足，无法获取到达日期")
                        consecutive_parse_failures += 1
                        if consecutive_parse_failures >= MAX_CONSECUTIVE_FAILURES:
                            self.logger.error(f"连续 {MAX_CONSECUTIVE_FAILURES} 行解析失败，停止当前循环")
                            break
                        continue
                    
                    # 健壮性过滤：只有当字符串包含 - 或 : 时才尝试进行日期转换
                    if "-" not in date_text and ":" not in date_text:
                        consecutive_parse_failures += 1
                        if consecutive_parse_failures >= MAX_CONSECUTIVE_FAILURES:
                            self.logger.error(f"连续 {MAX_CONSECUTIVE_FAILURES} 行解析失败，停止当前循环")
                            break
                        continue
                    
                    # 解析日期
                    arrival_date = self.parse_date(date_text)
                    
                    if not arrival_date:
                        consecutive_parse_failures += 1
                        if consecutive_parse_failures >= MAX_CONSECUTIVE_FAILURES:
                            self.logger.error(f"连续 {MAX_CONSECUTIVE_FAILURES} 行解析失败，停止当前循环")
                            break
                        continue
                    
                    # 重置连续失败计数器
                    consecutive_parse_failures = 0
                    
                    # 将到达日期转换为纯日期（去除时间部分）
                    arrival_date_only = arrival_date.replace(hour=0, minute=0, second=0, microsecond=0)
                    start_date_only = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
                    
                    # 检查处理步骤是否符合条件
                    step_match = step_text in self.TARGET_STEPS
                    
                    # 检查日期是否符合条件（到达日期 >= 起始日期，只比较日期部分）
                    date_match = arrival_date_only >= start_date_only
                    
                    # 检查是否符合筛选条件
                    if step_match and date_match:
                        pending_items.append({
                            "index": idx,
                            "step": step_text,
                            "arrival_date": arrival_date,
                            "arrival_date_str": date_text
                        })
                        self.logger.info(f"✓ 第 {idx + 1} 行符合条件: {step_text}, {date_text}")

                except Exception as e:
                    self.logger.warning(f"解析第 {idx + 1} 行时出错: {e}")
                    continue

            self.logger.info(f"共找到 {len(pending_items)} 条符合条件的待办流程")

        except Exception as e:
            self.logger.error(f"获取待办流程列表失败: {e}")

        return pending_items

    def scrape_detail_page(self, detail_page: Page) -> Optional[Dict[str, Any]]:
        """
        抓取详情页数据

        Args:
            detail_page: 详情页

        Returns:
            包含详情数据的字典，失败则返回 None
        """
        self.logger.info("正在抓取详情页数据...")

        data = {
            "申请单号": "",
            "申请日期": "",
            "申请部门": "",
            "申请人": "",
            "采购明细": []
        }

        try:
            # 提取申请单号
            try:
                application_number = detail_page.get_by_text("申请单号").locator("..").locator("..").locator("td").nth(1).inner_text().strip()
                data["申请单号"] = application_number
                self.logger.info(f"  申请单号: {application_number}")
            except:
                self.logger.warning("无法提取申请单号")

            # 提取申请日期
            try:
                application_date = detail_page.get_by_text("申请日期").locator("..").locator("..").locator("td").nth(1).inner_text().strip()
                data["申请日期"] = application_date
                self.logger.info(f"  申请日期: {application_date}")
            except:
                self.logger.warning("无法提取申请日期")

            # 提取申请部门
            try:
                department = detail_page.get_by_text("申请部门").locator("..").locator("..").locator("td").nth(1).inner_text().strip()
                data["申请部门"] = department
                self.logger.info(f"  申请部门: {department}")
            except:
                self.logger.warning("无法提取申请部门")

            # 提取申请人
            try:
                applicant = detail_page.get_by_text("申请人").locator("..").locator("..").locator("td").nth(1).inner_text().strip()
                data["申请人"] = applicant
                self.logger.info(f"  申请人: {applicant}")
            except:
                self.logger.warning("无法提取申请人")

            # 提取采购明细表格
            self.logger.info("正在提取采购明细表格...")
            purchasing_list = self._extract_purchasing_table(detail_page)
            data["采购明细"] = purchasing_list
            self.logger.info(f"  采购明细共 {len(purchasing_list)} 条记录")

            self.logger.info("详情页数据抓取完成！")
            return data

        except Exception as e:
            self.logger.error(f"抓取详情页数据失败: {e}")
            return None

    def _extract_purchasing_table(self, page: Page) -> List[Dict[str, str]]:
        """
        提取采购明细表格数据

        Args:
            page: 页面对象

        Returns:
            表格数据列表，每个元素是一行的字典
        """
        table_data = []

        try:
            # 查找包含"采购明细"的表格
            # 这里需要根据实际页面结构调整选择器
            table = page.locator("table:has-text('采购明细')")

            # 获取所有行
            rows = table.locator("tr").all()

            if len(rows) < 2:
                self.logger.warning("采购明细表格没有数据行")
                return table_data

            # 获取表头
            header_row = rows[0]
            headers = [cell.inner_text().strip() for cell in header_row.locator("th, td").all()]
            self.logger.debug(f"表头: {headers}")

            # 提取数据行
            for row in rows[1:]:  # 跳过表头
                cells = row.locator("td").all()
                row_data = {}

                for idx, cell in enumerate(cells):
                    if idx < len(headers):
                        row_data[headers[idx]] = cell.inner_text().strip()

                if row_data:
                    table_data.append(row_data)

        except Exception as e:
            self.logger.error(f"提取采购明细表格失败: {e}")

        return table_data

    def _find_table_in_frames(self, page: Page, depth: int = 0, max_depth: int = 5) -> tuple:
        """
        递归扫描所有 Frame，查找包含数据的表格

        Args:
            page: 页面对象（Page 或 Frame）
            depth: 当前递归深度
            max_depth: 最大递归深度

        Returns:
            (包含表格的页面对象, 表格信息描述) 或 (None, None)
        """
        indent = "  " * depth
        self.logger.debug(f"{indent}[Frame扫描] 深度 {depth}, URL: {page.url}")

        try:
            # 尝试在当前页面查找表格
            # 放宽条件：查找包含"处理步骤"或"到达日期"的表格
            tables = page.locator("table").all()
            
            for idx, table in enumerate(tables):
                try:
                    table_text = table.inner_text()
                    # 检查表格是否包含目标关键词
                    has_target = any(keyword in table_text for keyword in self.TARGET_STEPS) or \
                                "到达日期" in table_text or "到达时间" in table_text
                    
                    if has_target:
                        # 检查是否有数据行（至少有 tbody tr 或 tr）
                        rows = table.locator("tbody tr").all()
                        if len(rows) == 0:
                            rows = table.locator("tr").all()
                        
                        if len(rows) > 0:
                            self.logger.info(f"{indent}✓ 在深度 {depth} 找到包含数据的表格 (表格 #{idx + 1})")
                            return page, f"深度 {depth}, 表格 #{idx + 1}, {len(rows)} 行"
                except Exception as e:
                    self.logger.debug(f"{indent}  检查表格 #{idx + 1} 时出错: {e}")
                    continue

        except Exception as e:
            self.logger.debug(f"{indent}[Frame扫描] 查找表格时出错: {e}")

        # 如果当前页面没有找到，递归检查子 Frame
        if depth < max_depth:
            try:
                # 修复：统一使用 page.frames 属性
                # Page 和 Frame 对象都有 frames 属性，但需要正确处理
                frames = page.frames
                self.logger.debug(f"{indent}[Frame扫描] 找到 {len(frames)} 个子 Frame")
                
                for frame_idx, frame in enumerate(frames):
                    try:
                        self.logger.debug(f"{indent}[Frame扫描] 递归检查 Frame #{frame_idx + 1}: {frame.url}")
                        result_page, result_info = self._find_table_in_frames(frame, depth + 1, max_depth)
                        if result_page is not None:
                            return result_page, f"Frame #{frame_idx + 1}, {result_info}"
                    except Exception as e:
                        self.logger.debug(f"{indent}[Frame扫描] 检查 Frame #{frame_idx + 1} 时出错: {e}")
                        continue
            except Exception as e:
                self.logger.debug(f"{indent}[Frame扫描] 获取 Frame 列表时出错: {e}")

        # 未找到
        return None, None

    def _debug_page_structure(self, page: Page):
        """
        打印页面结构调试信息

        Args:
            page: 页面对象
        """
        self.logger.info("=" * 60)
        self.logger.info("页面结构调试信息:")
        self.logger.info("=" * 60)
        
        try:
            # 打印页面基本信息
            self.logger.info(f"页面 URL: {page.url}")
            self.logger.info(f"页面标题: {page.title()}")
            
            # 打印所有 HTML 标签名称
            self.logger.info("页面中的 HTML 标签:")
            try:
                all_elements = page.locator("*").all()
                tag_names = set()
                for elem in all_elements[:100]:  # 限制前100个元素
                    try:
                        tag_name = elem.evaluate("el => el.tagName")
                        tag_names.add(tag_name)
                    except:
                        pass
                self.logger.info(f"  标签列表: {', '.join(sorted(tag_names))}")
            except Exception as e:
                self.logger.warning(f"  获取标签列表失败: {e}")
            
            # 打印所有 iframe 信息
            try:
                iframes = page.locator("iframe").all()
                self.logger.info(f"找到 {len(iframes)} 个 iframe:")
                for idx, iframe in enumerate(iframes):
                    try:
                        src = iframe.get_attribute("src") or "无 src 属性"
                        name = iframe.get_attribute("name") or "无 name 属性"
                        id_attr = iframe.get_attribute("id") or "无 id 属性"
                        self.logger.info(f"  iframe #{idx + 1}: src={src}, name={name}, id={id_attr}")
                    except Exception as e:
                        self.logger.warning(f"  iframe #{idx + 1} 信息获取失败: {e}")
            except Exception as e:
                self.logger.warning(f"获取 iframe 信息失败: {e}")
            
            # 打印所有 Frame 信息
            try:
                frames = page.frames
                self.logger.info(f"找到 {len(frames)} 个 Frame:")
                for idx, frame in enumerate(frames):
                    self.logger.info(f"  Frame #{idx + 1}: {frame.url}")
            except Exception as e:
                self.logger.warning(f"获取 Frame 信息失败: {e}")
            
            # 打印所有表格信息
            try:
                tables = page.locator("table").all()
                self.logger.info(f"找到 {len(tables)} 个表格:")
                for idx, table in enumerate(tables):
                    try:
                        table_text = table.inner_text()[:100]  # 限制显示长度
                        rows = table.locator("tr").all()
                        self.logger.info(f"  表格 #{idx + 1}: {len(rows)} 行, 内容预览: '{table_text}'")
                    except Exception as e:
                        self.logger.warning(f"  表格 #{idx + 1} 信息获取失败: {e}")
            except Exception as e:
                self.logger.warning(f"获取表格信息失败: {e}")
            
            # 打印所有包含"处理步骤"或"到达日期"的元素
            try:
                target_texts = ["处理步骤", "到达日期", "到达时间"]
                for target_text in target_texts:
                    elements = page.get_by_text(target_text).all()
                    if len(elements) > 0:
                        self.logger.info(f"找到 {len(elements)} 个包含 '{target_text}' 的元素")
                        for elem_idx, elem in enumerate(elements[:3]):  # 只显示前3个
                            try:
                                tag_name = elem.evaluate("el => el.tagName")
                                text_content = elem.inner_text()[:50]
                                self.logger.info(f"  元素 #{elem_idx + 1}: <{tag_name}> 内容: '{text_content}'")
                            except:
                                pass
            except Exception as e:
                self.logger.warning(f"查找目标文本元素失败: {e}")
            
        except Exception as e:
            self.logger.error(f"打印页面结构时出错: {e}")
        
        self.logger.info("=" * 60)

    def format_data_for_export(self, data: Dict[str, Any]) -> Dict[str, str]:
        """
        格式化数据以便导出到 Excel

        Args:
            data: 原始数据

        Returns:
            格式化后的数据
        """
        # 将采购明细列表转换为 JSON 字符串
        import json
        purchasing_json = json.dumps(data["采购明细"], ensure_ascii=False, indent=2)

        return {
            "申请单号": data["申请单号"],
            "申请日期": data["申请日期"],
            "申请部门": data["申请部门"],
            "申请人": data["申请人"],
            "采购明细": purchasing_json
        }
