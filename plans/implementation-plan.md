# Easy-Buy 自动化采购助手 - 实施计划

## 阶段 1: 基础设施准备

### 1.1 更新 requirements.txt
```txt
playwright==1.40.0
python-dotenv==1.0.0
openpyxl==3.1.2
```

### 1.2 安装 Playwright 浏览器
```bash
playwright install msedge
```

---

## 阶段 2: 核心模块实现

### 2.1 配置管理模块 (ConfigManager)
**功能**: 读取 .env 文件中的配置

**实现要点**:
- 使用 `python-dotenv` 加载 .env
- 验证必需的配置项是否存在
- 提供配置访问接口

**代码结构**:
```python
class ConfigManager:
    def __init__(self):
        self.load_env()

    def load_env(self):
        # 加载 .env 文件

    def get(self, key):
        # 获取配置值
```

---

### 2.2 浏览器管理模块 (BrowserManager)
**功能**: 初始化和管理 Playwright 浏览器

**实现要点**:
- 使用 `playwright.sync_api` 同步 API
- 启动 Edge 浏览器: `channel="msedge"`, `headless=False`
- 设置 `http_credentials` 处理 Windows 身份验证
- 捕获新打开的页面

**代码结构**:
```python
class BrowserManager:
    def __init__(self, config):
        self.config = config
        self.playwright = None
        self.browser = None
        self.context = None
        self.main_page = None

    def start(self):
        # 初始化 Playwright
        # 启动浏览器
        # 创建带认证的 context

    def wait_for_new_page(self):
        # 等待新页面打开

    def close(self):
        # 关闭浏览器
```

---

### 2.3 导航流程模块 (NavigationHelper)
**功能**: 处理页面导航流程

**实现要点**:
- 点击"电子采购"按钮
- 捕获新窗口
- 点击"我的流程"
- 点击"待办流程"标签
- 每次点击后等待 `networkidle`

**代码结构**:
```python
class NavigationHelper:
    def __init__(self, browser_manager, logger):
        self.browser_manager = browser_manager
        self.logger = logger

    def navigate_to_electronic_purchase(self):
        # 点击电子采购，捕获新页面

    def navigate_to_my_processes(self, page):
        # 点击我的流程

    def navigate_to_pending_processes(self, page):
        # 点击待办流程标签
```

---

### 2.4 数据抓取模块 (DataScraper)
**功能**: 抓取待办流程和详情页数据

**实现要点**:
- 获取待办流程列表
- 筛选符合条件的单据
- 点击"处理"进入详情页
- 提取申请单号、申请日期、申请部门、申请人
- 提取"采购明细"表格数据

**代码结构**:
```python
class DataScraper:
    TARGET_STEPS = ["采购员采购处理", "采购员询价处理", "采购部分配任务"]

    def __init__(self, logger):
        self.logger = logger

    def get_pending_items(self, page, start_date):
        # 获取待办列表
        # 筛选: 处理步骤 in TARGET_STEPS and 到达日期 >= start_date

    def scrape_detail_page(self, detail_page):
        # 提取基本信息
        # 提取采购明细表格
        # 返回结构化数据
```

---

### 2.5 数据导出模块 (DataExporter)
**功能**: 将数据导出到 Excel

**实现要点**:
- 检查 D:\1.xlsx 是否存在
- 不存在则创建并写入表头
- 存在则追加数据
- 使用 `openpyxl` 操作 Excel

**代码结构**:
```python
class DataExporter:
    EXCEL_PATH = r"D:\1.xlsx"
    HEADERS = ["申请单号", "申请日期", "申请部门", "申请人", "采购明细"]

    def __init__(self, logger):
        self.logger = logger

    def export(self, data_list):
        # 追加数据到 Excel
```

---

### 2.6 GUI 界面模块 (EasyBuyGUI)
**功能**: 创建用户界面

**实现要点**:
- 使用 `tkinter`
- 组件:
  - 日期输入框 (Entry 或 DateEntry)
  - 开始运行按钮
  - 停止按钮
  - 日志文本框 (ScrolledText)
- 日志实时输出到文本框

**代码结构**:
```python
class EasyBuyGUI:
    def __init__(self, main_controller):
        self.main_controller = main_controller
        self.root = tk.Tk()
        self.setup_ui()

    def setup_ui(self):
        # 创建日期输入框
        # 创建运行按钮
        # 创建日志文本框

    def log(self, message):
        # 输出日志到文本框

    def set_running_state(self, running):
        # 更新按钮状态
```

---

### 2.7 主控制器 (MainController)
**功能**: 协调各模块，实现主循环

**实现要点**:
- 初始化所有模块
- 实现 10 分钟定时刷新逻辑
- 协调数据抓取和导出
- 处理异常和日志

**代码结构**:
```python
class MainController:
    REFRESH_INTERVAL = 600  # 10 分钟

    def __init__(self):
        self.config = ConfigManager()
        self.logger = Logger()
        self.browser_manager = BrowserManager(self.config)
        self.navigator = NavigationHelper(self.browser_manager, self.logger)
        self.scraper = DataScraper(self.logger)
        self.exporter = DataExporter(self.logger)
        self.gui = EasyBuyGUI(self)
        self.running = False

    def start(self, start_date):
        # 启动浏览器
        # 进入主循环

    def main_loop(self, start_date):
        while self.running:
            # 刷新待办列表
            # 抓取并导出数据
            # 等待 10 分钟

    def stop(self):
        # 停止运行
```

---

### 2.8 日志模块 (Logger)
**功能**: 统一日志管理

**实现要点**:
- 同时输出到控制台和 GUI
- 支持不同日志级别
- 时间戳格式化

**代码结构**:
```python
class Logger:
    def __init__(self, gui_callback=None):
        self.gui_callback = gui_callback

    def info(self, message):
        # 输出 INFO 级别日志

    def warning(self, message):
        # 输出 WARNING 级别日志

    def error(self, message):
        # 输出 ERROR 级别日志
```

---

## 阶段 3: 主程序入口

### 3.1 main.py 结构
```python
import sys
import tkinter as tk
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from modules.config_manager import ConfigManager
from modules.browser_manager import BrowserManager
from modules.navigation_helper import NavigationHelper
from modules.data_scraper import DataScraper
from modules.data_exporter import DataExporter
from modules.logger import Logger
from modules.gui import EasyBuyGUI
from modules.main_controller import MainController


def main():
    """程序入口"""
    controller = MainController()
    controller.gui.root.mainloop()


if __name__ == "__main__":
    main()
```

---

## 阶段 4: 关键实现细节

### 4.1 Windows 身份验证处理
```python
context = browser.new_context(
    http_credentials={
        "username": config.get("BHSS_ACCOUNT"),
        "password": config.get("BHSS_PASSWORD")
    }
)
```

### 4.2 新页面捕获
```python
def wait_for_new_page(self, timeout=30000):
    with self.context.expect_page(timeout=timeout) as page_info:
        return page_info.value
```

### 4.3 网络等待
```python
page.wait_for_load_state("networkidle", timeout=60000)
```

### 4.4 日期比较
```python
from datetime import datetime

def parse_date(date_str):
    # 解析日期字符串为 datetime 对象
    return datetime.strptime(date_str, "%Y-%m-%d")
```

### 4.5 表格数据提取
```python
# 假设表格是 <table> 元素
table = page.locator("table:has-text('采购明细')")
rows = table.locator("tr").all()
for row in rows[1:]:  # 跳过表头
    cells = row.locator("td").all()
    # 提取单元格数据
```

---

## 阶段 5: 测试和调试

### 5.1 单元测试重点
- 配置加载
- 日期解析
- Excel 写入

### 5.2 集成测试重点
- 完整的导航流程
- 数据抓取和导出
- 定时刷新逻辑

### 5.3 调试建议
- 使用 `headless=False` 观察浏览器行为
- 添加 `page.screenshot()` 保存截图
- 详细记录每一步的日志

---

## 阶段 6: 异常处理

### 6.1 需要处理的异常
| 异常类型 | 处理方式 |
|----------|----------|
| TimeoutError | 增加超时时间，重试 |
| ElementNotFoundError | 记录日志，跳过当前项 |
| PermissionError | 检查 Excel 文件权限 |
| LoginError | 提示用户检查账号密码 |

### 6.2 重试机制
```python
def retry_on_failure(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)  # 指数退避
```

---

## 实施顺序

1. 更新 requirements.txt
2. 创建项目目录结构
3. 实现 ConfigManager
4. 实现 Logger
5. 实现 BrowserManager
6. 实现 NavigationHelper
7. 实现 DataScraper
8. 实现 DataExporter
9. 实现 EasyBuyGUI
10. 实现 MainController
11. 整合到 main.py
12. 测试和调试
