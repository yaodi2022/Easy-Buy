"""
数据导出模块
负责将数据导出到 Excel 文件
"""
from pathlib import Path
from typing import List, Dict, Any
import openpyxl
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from modules.logger import Logger


class DataExporter:
    """数据导出器"""

    # Excel 文件路径
    EXCEL_PATH = r"D:\1.xlsx"

    # 表头
    HEADERS = ["申请单号", "申请日期", "申请部门", "申请人", "采购明细"]

    def __init__(self, logger: Logger):
        """
        初始化数据导出器

        Args:
            logger: 日志管理器
        """
        self.logger = logger
        self.excel_path = Path(self.EXCEL_PATH)

    def export(self, data_list: List[Dict[str, str]]):
        """
        导出数据到 Excel

        Args:
            data_list: 要导出的数据列表
        """
        if not data_list:
            self.logger.warning("没有数据需要导出")
            return

        self.logger.info(f"正在导出 {len(data_list)} 条数据到 {self.EXCEL_PATH}...")

        try:
            # 检查文件是否存在
            if self.excel_path.exists():
                # 文件存在，追加数据
                self._append_to_excel(data_list)
            else:
                # 文件不存在，创建新文件
                self._create_new_excel(data_list)

            self.logger.info(f"数据导出成功！共 {len(data_list)} 条")

        except PermissionError:
            self.logger.error(f"无法访问文件 {self.EXCEL_PATH}，请检查文件是否被其他程序打开")
        except Exception as e:
            self.logger.error(f"导出数据到 Excel 失败: {e}")

    def _create_new_excel(self, data_list: List[Dict[str, str]]):
        """
        创建新的 Excel 文件并写入数据

        Args:
            data_list: 要写入的数据列表
        """
        self.logger.info("创建新的 Excel 文件...")

        # 创建工作簿
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "采购数据"

        # 写入表头
        for col_idx, header in enumerate(self.HEADERS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # 写入数据
        for row_idx, data in enumerate(data_list, start=2):
            for col_idx, header in enumerate(self.HEADERS, start=1):
                value = data.get(header, "")
                ws.cell(row=row_idx, column=col_idx, value=value)

        # 调整列宽
        self._adjust_column_width(ws)

        # 保存文件
        wb.save(self.EXCEL_PATH)
        self.logger.info(f"Excel 文件已创建: {self.EXCEL_PATH}")

    def _append_to_excel(self, data_list: List[Dict[str, str]]):
        """
        追加数据到现有 Excel 文件

        Args:
            data_list: 要追加的数据列表
        """
        self.logger.info("追加数据到现有 Excel 文件...")

        # 打开现有工作簿
        wb = openpyxl.load_workbook(self.EXCEL_PATH)
        ws = wb.active

        # 获取当前最大行数
        start_row = ws.max_row + 1

        # 写入数据
        for row_idx, data in enumerate(data_list, start=start_row):
            for col_idx, header in enumerate(self.HEADERS, start=1):
                value = data.get(header, "")
                ws.cell(row=row_idx, column=col_idx, value=value)

        # 调整列宽
        self._adjust_column_width(ws)

        # 保存文件
        wb.save(self.EXCEL_PATH)
        self.logger.info(f"数据已追加到 {self.EXCEL_PATH}，从第 {start_row} 行开始")

    def _adjust_column_width(self, ws):
        """
        调整列宽以适应内容

        Args:
            ws: 工作表对象
        """
        for col_idx, column in enumerate(ws.columns, start=1):
            max_length = 0
            column_letter = get_column_letter(col_idx)

            for cell in column:
                try:
                    if cell.value:
                        cell_length = len(str(cell.value))
                        if cell_length > max_length:
                            max_length = cell_length
                except:
                    pass

            # 设置列宽，最大不超过 50
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    def export_single(self, data: Dict[str, str]):
        """
        导出单条数据

        Args:
            data: 要导出的数据
        """
        self.export([data])

    def get_row_count(self) -> int:
        """
        获取 Excel 文件中的数据行数（不包括表头）

        Returns:
            数据行数，如果文件不存在则返回 0
        """
        if not self.excel_path.exists():
            return 0

        try:
            wb = openpyxl.load_workbook(self.EXCEL_PATH, read_only=True)
            ws = wb.active
            row_count = ws.max_row - 1  # 减去表头
            wb.close()
            return max(0, row_count)
        except Exception as e:
            self.logger.error(f"读取 Excel 文件失败: {e}")
            return 0
