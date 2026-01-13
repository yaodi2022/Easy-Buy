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
    TARGET_STEPS = ["采购员采购处理", "采购员询价处理", "采购部分配任务"]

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
            date_str: 日期字符串，支持多种格式

        Returns:
            解析后的 datetime 对象，失败则返回 None
        """
        date_formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y年%m月%d日",
            "%m/%d/%Y",
        ]

        for fmt in date_formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue

        self.logger.warning(f"无法解析日期: {date_str}")
        return None

    def get_pending_items(self, page: Page, start_date: datetime) -> List[Dict[str, Any]]:
        """
        获取符合条件的待办流程列表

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
            # 查找待办流程表格
            # 这里需要根据实际页面结构调整选择器
            # 假设表格有表头，每行包含处理步骤和到达日期

            # 获取表格的所有行
            rows = page.locator("table tbody tr").all()

            self.logger.info(f"找到 {len(rows)} 行待办流程")

            for idx, row in enumerate(rows):
                try:
                    # 提取处理步骤
                    # 假设处理步骤在某一列中，需要根据实际情况调整
                    step_cell = row.locator("td").nth(2)  # 假设第3列是处理步骤
                    step_text = step_cell.inner_text().strip()

                    # 提取到达日期
                    # 假设到达日期在某一列中，需要根据实际情况调整
                    date_cell = row.locator("td").nth(3)  # 假设第4列是到达日期
                    date_text = date_cell.inner_text().strip()

                    # 解析日期
                    arrival_date = self.parse_date(date_text)

                    # 检查是否符合筛选条件
                    if step_text in self.TARGET_STEPS and arrival_date and arrival_date >= start_date:
                        pending_items.append({
                            "index": idx,
                            "step": step_text,
                            "arrival_date": arrival_date,
                            "arrival_date_str": date_text
                        })
                        self.logger.info(f"  ✓ 第 {idx + 1} 行符合条件: {step_text}, {date_text}")
                    else:
                        self.logger.debug(f"  ✗ 第 {idx + 1} 行不符合条件: {step_text}, {date_text}")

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
