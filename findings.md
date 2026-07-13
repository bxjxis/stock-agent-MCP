# Findings — 投研 MCP Server

## 关于 OpenClaw
- 定位：orchestrator / host，相当于"产品经理"
- 自身无分析能力，通过 MCP 协议调用后端工具
- 支持多模型（DeepSeek、Claude 等）
- 处理 Telegram/企业微信 的消息路由（用户侧已有）

## 关于投研 Skills
- 已有：`/investment-research`、`/investment-team`、`/portfolio-review` 等
- 支持 A股（东方财富+巨潮）、港股（aastocks）、美股（macrotrends+stockanalysis）
- 核心依赖：WebSearch 实时数据 + 模型推理
- 框架：巴菲特-芒格-段永平-李录 四大师

## 关于 DeepSeek
- DeepSeek-V3：通用分析，~$0.27/M tokens（vs Claude ~$3/M）
- DeepSeek-R1：推理模型，适合复杂估值计算
- 不含内置 WebSearch，需外接 Tavily

## 关于 Tavily
- 专为 AI agent 设计的搜索 API
- 免费额度：1000次/月
- 返回结构化内容，比直接爬网页干净
- 接入极简：`pip install tavily-python`
- 适合：新闻、分析师报告、近期事件等非结构化内容

## 关于 AkShare（新增）
- GitHub 6k+ Stars，AI4Finance 生态
- 覆盖 A股、港股、美股、宏观数据
- 返回 pandas DataFrame，数字精确
- `pip install akshare`，无需 API key
- 适合：PE/PB/ROE/现金流/历史股价等结构化财务指标
- 与 Tavily 分工：AkShare 取数字，Tavily 取叙事

## 数据分工（确认）
```
AkShare → 财务报表数字（ROE、净利润、现金流、历史PE）
Tavily  → 新闻、管理层言论、分析师报告、近期事件
DeepSeek → 综合以上数据做四大师框架分析
```

## 关键限制
- Telegram 单条消息上限：4096 字符；投研报告通常远超此限
  → 解决方案待定：分段发送 / 发文件 / 只发摘要+完整报告存文件
- Railway 免费额度：500小时/月，够低频使用
- Tavily 免费额度：1000次/月，每次 investment_research 约消耗 5-10 次搜索
  → 1-2 用户，每月约 50-100 次分析，边界够用

## 参考的已完成报告
- 京东方A（000725）→ `C:/Users/fengdezhao/京东方A投资研究报告.md`
- 康宁（GLW）→ `C:/Users/fengdezhao/康宁GLW投资研究报告_20260712.md`
- VOO → `C:/Users/fengdezhao/VOO标普500投资研究报告.md`
