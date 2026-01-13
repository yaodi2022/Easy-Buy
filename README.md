# Easy-Buy 自动化采购助手

一个基于 Playwright 和 tkinter 的自动化采购助手，用于监控和抓取内网采购系统的待办流程数据。

## 功能特性

- ✅ 自动登录内网采购系统（支持 Windows 身份验证）
- ✅ 自动导航到待办流程页面
- ✅ 智能筛选待处理单据
- ✅ 自动抓取详情页数据
- ✅ 数据导出到 Excel (D:\1.xlsx)
- ✅ 每 10 分钟自动刷新
- ✅ 友好的 GUI 界面
- ✅ 实时日志输出

## 系统要求

- Windows 11
- Python 3.8+
- Microsoft Edge 浏览器

## 安装步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 Playwright 浏览器

```bash
playwright install msedge
```

### 3. 配置环境变量

编辑 `.env` 文件，填入您的账号密码和内网地址：

```env
BHSS_ACCOUNT=你的工号
BHSS_PASSWORD=你的密码
BASE_URL=http://portal.bhss.com.cn
```

## 使用方法

### 启动程序

```bash
python main.py
```

### 操作步骤

1. 在 GUI 界面中设置起始日期（格式：YYYY-MM-DD）
2. 点击"开始运行"按钮
3. 程序将自动：
   - 启动 Edge 浏览器
   - 登录内网系统
   - 导航到待办流程页面
   - 筛选符合条件的单据
   - 抓取数据并导出到 Excel
   - 每 10 分钟自动刷新
4. 点击"停止运行"按钮停止程序

## 筛选条件

程序会自动筛选符合以下条件的待办流程：

- **处理步骤** 属于以下之一：
  - 采购员采购处理
  - 采购员询价处理
  - 采购部分配任务
- **到达日期** >= 用户输入的起始日期

## 数据导出

所有抓取的数据会自动追加到 `D:\1.xlsx` 文件中，包含以下字段：

| 字段名 | 说明 |
|--------|------|
| 申请单号 | 采购申请单号 |
| 申请日期 | 申请提交日期 |
| 申请部门 | 申请部门名称 |
| 申请人 | 申请人姓名 |
| 采购明细 | 采购明细表格数据（JSON 格式） |

## 项目结构

```
Easy-Buy/
├── main.py                    # 程序入口
├── requirements.txt           # 依赖列表
├── .env                       # 环境配置
├── README.md                  # 说明文档
├── modules/                   # 模块目录
│   ├── __init__.py
│   ├── config_manager.py      # 配置管理
│   ├── logger.py              # 日志管理
│   ├── browser_manager.py     # 浏览器管理
│   ├── navigation_helper.py   # 导航助手
│   ├── data_scraper.py        # 数据抓取
│   ├── data_exporter.py       # 数据导出
│   ├── gui.py                 # GUI 界面
│   └── main_controller.py     # 主控制器
└── plans/                     # 设计文档
    ├── architecture.md        # 架构设计
    └── implementation-plan.md # 实施计划
```

## 注意事项

1. 确保 D 盘有写入权限
2. 确保 Excel 文件 `D:\1.xlsx` 未被其他程序打开
3. 内网加载较慢，程序会在关键操作后等待网络空闲
4. 首次运行可能需要根据实际页面调整选择器

## 故障排除

### 登录失败
- 检查 `.env` 文件中的账号密码是否正确
- 确认内网地址是否可访问

### 无法找到页面元素
- 可能是页面结构发生变化
- 检查日志中的错误信息
- 可能需要调整选择器

### Excel 写入失败
- 确保文件未被其他程序打开
- 检查 D 盘是否有写入权限

## 开发说明

详细的架构设计和实施计划请参考：
- [架构设计](plans/architecture.md)
- [实施计划](plans/implementation-plan.md)

## 许可证

本项目仅供内部使用。
