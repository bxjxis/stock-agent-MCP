# 投研 MCP Server — Task Plan

## 项目目标
将投资研究 skill 封装为云端 MCP Server，由 OpenClaw 调度，用户通过 Telegram 或企业微信触发，返回投研报告。

## 技术栈决策（已确认）
| 层 | 方案 | 原因 |
|----|------|------|
| MCP 框架 | FastMCP (Python) | 最简，~50行起步 |
| 分析模型 | DeepSeek-V3 API | 价格约1/10 Claude，质量够用 |
| 实时数据（新闻/报告）| Tavily Search API | 免费1000次/月，非结构化内容 |
| 金融结构化数据 | AkShare | A股/港股/美股精确财务数据，pip install |
| 部署平台 | Railway | git push 即部署，免费额度够1-2人用 |
| 调度层 | OpenClaw（用户自己的） | 处理对话上下文、Telegram 路由 |
| WeCom 接入 | Vibe-Trading | OpenClaw 不支持企业微信，Vibe-Trading 作适配层 |

## 架构图
```
Telegram 用户
    ↓
OpenClaw（上下文管理 + 路由）
    ↓ MCP 协议
                        ┌─────────────────────────────┐
WeCom 用户              │  投研 MCP Server（Railway）  │
    ↓                   │                             │
Vibe-Trading ──────────►│  AkShare   Tavily  DeepSeek │
（WeCom 适配层）        │  （财务数据）（新闻）（分析）  │
                        └─────────────────────────────┘
                                    ↓
                          200字摘要 → 用户
                          完整报告 → 存文件
```

## 暴露的 MCP Tools（计划）
| Tool 名称 | 参数 | 对应 skill |
|-----------|------|-----------|
| `investment_research` | ticker, company | /investment-research |
| `investment_team` | ticker | /investment-team |
| `portfolio_review` | holdings (str) | /portfolio-review |

## 阶段计划

### Phase 1 — 本地跑通 [x]
- [x] 初始化项目结构
- [x] 实现 Tavily 搜索封装
- [x] 实现 DeepSeek API 调用封装
- [x] 实现 `investment_research` tool（最简版）
- [x] 本地测试：永和股份(605020)验证通过，报告质量高

### Phase 2 — 完整 tools [x]
- [x] 实现 `investment_team` tool（3轮多空对辩，永和股份测试通过）
- [x] 实现 `portfolio_review` tool
- [x] 提示词移植：四大师框架嵌入 system prompt

### Phase 3 — 部署 [ ]
- [ ] Railway 项目创建
- [ ] 环境变量配置（DEEPSEEK_API_KEY, TAVILY_API_KEY）
- [ ] 部署验证

### Phase 4 — 渠道接入 [ ]
- [ ] Telegram：提供 MCP Server URL 给 OpenClaw 接入
- [ ] 端到端测试：Telegram → OpenClaw → MCP → 报告
- [ ] WeCom：配置 Vibe-Trading 接入企业微信
- [ ] 端到端测试：WeCom → Vibe-Trading → MCP → 报告

## 开放问题
- [x] 费用谁承担？→ **server 承担，key 放环境变量**
- [x] 报告太长怎么处理？→ **只发200字摘要，完整报告存文件**
- [ ] 是否需要缓存？同一个 ticker 短时间内重复查询
- [x] Vibe-Trading 与 OpenClaw 分工确认：Telegram → OpenClaw，WeCom → Vibe-Trading

## 工具评估记录
| 工具 | 决定 | 理由 |
|------|------|------|
| FinRobot | ❌ 跳过 | 与现有 skills 框架重复 |
| Vibe-Trading | ✅ 加入 | OpenClaw 不支持 WeCom，Vibe-Trading 补位 |
| AkShare | ✅ 加入 | 结构化财务数据，解决 Tavily 数字精度问题 |
| Ghostfolio | ❌ 跳过 | 超出范围，YAGNI |
