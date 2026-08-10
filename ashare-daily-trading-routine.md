# A股短线交易日常流程

> 收盘后运行（A股收盘时间 15:00 北京时间）。正常日约 15 分钟。
>
> **T+1 提醒：当天买入当天不能卖。入场前的判断标准需比 US routine 更严格。**

---

## Phase 1 — 市场关卡（必须通过才进行后续步骤）

### Step 1: 市场宽度

```powershell
python "d:\skill+mcp\ai-berkshire\tools\ashare_breadth.py" `
  --output-dir "d:\skill+mcp\reports"
```

关键指标：
- `breadth_score` = 上涨家数 / 总有效家数 × 100（已剔除 ST）
- `limit_up_count` / `limit_down_count`（接近涨跌停家数）
- `total_amount_yi`（全市场成交额，参考流动性）

> **脚本说明**: 分页拉取全市场（主板+创业板+科创板），统计真实宽度，不依赖抽样。

### Step 2: 宽度研判

将 Step 1 输出的数字（breadth_score / limit_up_count / total_amount_yi）直接粘贴给 Claude，
问："今日 A 股宽度 XX%，涨停 XX 家，成交 XX 亿，市场强弱如何判断？"

> `/market-breadth-analyzer` 是 US 数据技能，不直接适配。用脚本输出 + 自然语言提问替代。

### 关卡决策

| 宽度得分 | 涨停家数 | 操作 |
|---------|---------|------|
| ≥ 60    | > 30    | ✅ 进入 Phase 2 |
| ≥ 60    | ≤ 30    | ✅ 进入 Phase 2，降低期望 |
| 40–59   | 任意    | ⚠️ 仅维护现有仓位，不新增 |
| < 40    | 任意    | 🛑 资金保护模式，等待 |

> 关卡为"仅维护/资金保护"的日子，跑 `/portfolio-review` 管理存量仓位，而不是找新仓。

---

## Phase 2 — 候选筛选（仅限关卡通过后）

### Step 3: 动量筛选

```powershell
python "d:\skill+mcp\ai-berkshire\tools\ashare_momentum_screen.py" `
  --top 100 `
  --min-amount 2 `
  --min-vol-ratio 1.5 `
  --output-dir "d:\skill+mcp\reports"
```

**硬过滤（任一不过即剔除）**：
- ST/*ST → 直接跳过
- 涨幅 ≥ 8.5%（10cm 股）或 ≥ 17%（20cm 股）→ 接近/达到涨停，无法正常买入
- 价格 < 5 元 → 低价股噪音太多
- 成交额 < 2 亿 → 流动性不足
- 价格/成交额字段缺失 → 直接 REJECTED，不放行

将 `ACTIONABLE` 列表粘贴给 Claude，问："这几只票的动量形态和量价结构如何？"

> `/stockbee-momentum-burst-screener` 是 US 方法论技能，依赖 FMP API 和 US 数据假设，
> 不直接复用。用脚本输出 + 自然语言提问替代；形态判断逻辑（量价结构、突破确认）可参考。

### 读取结果

| 结果 | 说明 | 操作 |
|------|------|------|
| `ACTIONABLE` | 全部过滤通过 | 进入 Phase 3 验证 |
| `WATCH` | 量比偏低但其余OK | 加观察名单，次日确认 |
| `REJECTED` | 硬过滤不通过 | 忽略 |

---

## Phase 3 — 个股验证（每个 ACTIONABLE 候选）

### Step 4: 获取实时行情

```powershell
python "d:\skill+mcp\ai-berkshire\tools\ashare_data.py" quote 300750
```

替换为候选代码。输出现含 **涨停价/跌停价 + 52周最高/最低**，直接用来判断：
- 当前涨幅是否仍在合理区间（未突然封板）
- **距涨停距离 = (涨停价 − 现价) / 现价**，≥ 5% 才有空间（不追高封板）
- 现价 vs 52周最高：是否创新高 / 延伸过度
- 成交额和量比是否持续

### Step 5: 周线分析（脚本直出，无需截图）

```powershell
python "d:\skill+mcp\ai-berkshire\tools\ashare_data.py" kline 300750
```

输出近 60 根**周线 OHLC + 周线均线（MA5/10/20/30）+ 距各均线乖离 + 区间高低**。
把输出粘给 Claude，或直接让 Claude 判断：
- 趋势方向与强度（均线排列、价格相对 MA 位置）
- 关键支撑/压力位（均线簇、前高前低、缺口）
- 2-3 个概率加权场景和价格目标

> 想看形态细节仍可加粘周线截图；`kline` 命令已覆盖多数判断，默认无需截图。
> `--period day|month` 可切日线/月线，`--count N` 调根数。

✅ 周线确认突破方向 → 继续  
❌ 延伸过度、下行趋势、出现派发 → 跳过

**A股附加检查（T+1 决定必须在买入前完成）**：
- [ ] 距涨停距离 ≥ 5%（用 Step 4 的涨停价直接算）
- [ ] 近日无大股东减持公告
- [ ] 无短期业绩雷公告风险

> 可选增强：候选出来后跑 `/quality-screen` 做基本面去劣；个股突然异动时跑 `/news-pulse` 归因，判断能不能追。

### Step 6: 亏损上限检查

```
/drawdown-circuit-breaker
```

确认本周/本月亏损未触及上限。

> 该技能读取本地 `state/theses/` 目录的 trader-memory 状态文件，不依赖 US 市场数据，A 股可直接使用。
> 如尚未建立 trader-memory 体系，手动确认：本周亏损 < 账户 2%，本月亏损 < 账户 6%。

### Step 7: 仓位计算

```powershell
python "d:\skill+mcp\ai-berkshire\tools\ashare_position_sizer.py" `
  --entry 52.30 `
  --stop 49.80 `
  --account-size 500000 `
  --risk-pct 1.0
```

替换实际数字。

**A股注意事项**：
- 止损从**次一交易日**生效（T+1），入场时必须预留一天的隔夜波动空间
- 如输出 `NO_TRADE`（持仓不足 1 手）→ 直接放弃，不强买零散股
- 科创板部分个股最低 200 股：加 `--lot-size 200`

### Step 8: 入场纪律关卡

```
/pre-trade-discipline-gate
```

下单前运行。拦截：报复性交易、超额持仓、市场状态与入场不匹配。

> 该技能读取本地检查清单和 workflow artifacts，不依赖 US 数据，A 股可直接使用。
> 如未配置，手动过检查项：(1) 今日不亏损 (2) 非报复性交易 (3) 宽度确认通过 (4) 仓位未超限。

---

## Phase 4 — 收盘日志（每笔已平仓交易）

### Step 9: 交易复盘

```
/signal-postmortem
```

每笔已平仓交易：记录触发原因、结果、下次改进点。

### Step 10: 记忆库更新

```
/trader-memory-core
```

将交易记入日志，积累个人边际优势数据库。

---

## 快速参考 — 分数阈值

| 宽度得分 | 市场状态 | 最多新开仓 |
|---------|---------|----------|
| 80–100  | 强势    | 满仓，最多 3 个新仓 |
| 60–79   | 健康    | 正常，最多 2 个新仓 |
| 40–59   | 中性    | 0 个新仓，维护已有 |
| 0–39    | 弱势/危险 | 出场或持现金 |

## A股 vs US Routine 关键差异

| 项目 | US Routine | A股版本 |
|-----|-----------|--------|
| 宽度数据 | TraderMonty CSV | 东方财富分页拉全市场 |
| 筛选数据源 | FMP API + 固定 symbol 列表 | 东方财富涨幅榜 + 多重硬过滤 |
| 止损执行 | 当天可执行 | T+1，只能次日生效 |
| 追高判断 | 看 chart 位置 | 额外检查距涨停距离（硬截止 15%以内） |
| 买入单位 | 任意股数 | 100 股/手，不足 1 手 = NO_TRADE |
| ST 股 | 无对应 | 硬剔除，不进筛选 |

---

## 技能调用汇总

| Phase | Claude Skill | 脚本 |
|-------|-------------|------|
| 关卡 | `/market-breadth-analyzer` | `ashare_breadth.py` |
| 筛选 | `/stockbee-momentum-burst-screener` | `ashare_momentum_screen.py` |
| 行情 | —（直接看输出） | `ashare_data.py quote` |
| 验证 | `/technical-analyst` | _(图表截图，无脚本)_ |
| 风控 | `/drawdown-circuit-breaker` | _(读状态文件)_ |
| 仓位 | `/position-sizer` | `ashare_position_sizer.py` |
| 纪律 | `/pre-trade-discipline-gate` | _(检查清单文件)_ |
| 日志 | `/signal-postmortem` | _(线下)_ |
| 日志 | `/trader-memory-core` | `trader_memory_cli.py` |
