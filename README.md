# 藕汤小馆 · 电商客服 + 质检助手

两个 AI 应用，覆盖「面向客户的对话系统」和「面向管理的数据分析」两条主线。

## 项目结构

```
kefu-web/
├── app.py              网页版客服（Streamlit + SQLite）
├── kefu.py             命令行版客服（多轮对话）
├── 质检助手.py          客服对话质检（CSV → 大模型 → 报表）
├── 建数据库.py          把订单数据转成 SQLite
├── 练习3-SQL查订单.py   SQL 查询练习
├── config.example.py   配置模板（复制改名为 config.py 后填 Key）
├── 订单数据.json        订单数据（15 条，覆盖 5 种状态）
└── 质检-聊天记录.csv    质检测试数据（10 条对话）
```

## 作品一：电商客服

- 订单查询用代码确定性完成（正则抽单号 + SQL 查表），话术组织交给大模型
- 核心规则：**已退款订单不输出快递单号**，查不到订单不猜测，议价/投诉转人工
- 三种形态：阿里云百炼工作流 / 命令行 / Streamlit 网页版
- 订单数据演进：硬编码字典 → JSON 文件 → SQLite 数据库

## 作品二：客服质检助手

- 读 CSV 聊天记录，逐条用大模型判断四个维度：违规、漏答、情绪升级、响应质量
- 让模型输出结构化 JSON，代码汇总成统计报表
- 10 条测试对话 10/10 判定正确

## 快速开始

```bash
# 1. 安装依赖
pip install requests streamlit

# 2. 配置 Key
# 复制 config.example.py 为 config.py，填入你的 DeepSeek API Key

# 3. 生成数据库
python 建数据库.py

# 4. 运行网页版客服
streamlit run app.py

# 5. 运行质检助手
python 质检助手.py
```

## 技术栈

Python · Streamlit · SQLite · DeepSeek API · 阿里云百炼 · 提示词工程
