# Easy-Buy 自动化采购助手 (CDP接管模式)

一个基于 Playwright 和 tkinter 的自动化采购助手，使用 CDP (Chrome DevTools Protocol) 接管现有 Edge 浏览器，监控和抓取内网采购系统的待办流程数据。

## 功能特性

- ✅ **CDP接管模式**：通过 CDP 接管已登录的 Edge 浏览器，无需自动登录
- ✅ 手动登录：用户手动完成登录过程，更安全可靠
- ✅ 智能筛选待处理单据
- ✅ 自动抓取详情页数据
- ✅ 数据导出到 Excel (D:\1.xlsx)
- ✅ 每 10 分钟自动刷新
- ✅ 友好的 GUI 界面
- ✅ 实时日志输出（带时间戳）
- ✅ 线程安全：Playwright 后台运行日志安全推送到 GUI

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

编辑 `.env` 文件，填入内网地址：

```env
BASE_URL=http://portal.bhss.com.cn
```

## 使用方法

### 启动程序

```bash
python main.py
```

### 操作步骤

1. **使用调试模式启动 Edge 浏览器**：
   ```bash
   msedge.exe --remote-debugging-port=9222
   ```
   或者创建快捷方式，在目标后添加 `--remote-debugging-port=9222`

2. **手动登录内网系统**：
   - 在已启动的 Edge 浏览器中访问内网系统
   - 完成登录过程（包括 NTLM 身份验证）

3. **停留在待办流程页面**：
   - 导航到待办流程页面
   - 确保页面加载完成

4. **运行程序**：
   - 在 GUI 界面中设置起始日期（格式：YYYY-MM-DD）
   - 点击"开始运行"按钮
   - 程序将自动：
     - 通过 CDP 连接到 Edge 浏览器
     - 检查页面状态
     - 筛选符合条件的单据
     - 抓取数据并导出到 Excel
     - 每 10 分钟自动刷新
   - 点击"停止运行"按钮停止程序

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
├── .env                       # 环境配置（无需账号密码）
├── README.md                  # 说明文档
├── modules/                   # 模块目录
│   ├── __init__.py
│   ├── config_manager.py      # 配置管理
│   ├── logger.py              # 日志管理
│   ├── browser_manager.py     # 浏览器管理（CDP接管）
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

1. **必须先使用调试模式启动 Edge 浏览器**：
   ```bash
   msedge.exe --remote-debugging-port=9222
   ```

2. **必须手动登录内网系统**：程序不再自动登录，需要用户手动完成登录过程

3. **确保停留在待办流程页面**：程序启动后会检查页面状态，确保在待办流程页面

4. 确保 D 盘有写入权限

5. 确保 Excel 文件 `D:\1.xlsx` 未被其他程序打开

6. 内网加载较慢，程序会在关键操作后等待网络空闲

7. 首次运行可能需要根据实际页面调整选择器

## 故障排除

### CDP 连接失败

**错误信息**：`CDP 连接失败`

**解决方案**：
1. 确认已使用调试模式启动 Edge：`msedge.exe --remote-debugging-port=9222`
2. 确认 9222 端口未被占用
3. 手动登录内网系统
4. 确保停留在待办流程页面

### 未找到待办流程元素

**错误信息**：`未找到'待办流程'或'列表'相关元素`

**解决方案**：
1. 确保浏览器停留在待办流程页面
2. 检查页面是否加载完成
3. 可能需要根据实际页面调整选择器

### Excel 写入失败

**错误信息**：`无法访问文件 D:\1.xlsx`

**解决方案**：
1. 确保文件未被其他程序打开
2. 检查 D 盘是否有写入权限

### 页面元素选择器问题

**现象**：无法找到页面元素

**解决方案**：
1. 使用 Playwright Inspector 检查页面元素
2. 根据实际页面结构调整选择器
3. 检查日志中的错误信息

## 开发说明

详细的架构设计和实施计划请参考：
- [架构设计](plans/architecture.md)
- [实施计划](plans/implementation-plan.md)

## 许可证

本项目仅供内部使用。
