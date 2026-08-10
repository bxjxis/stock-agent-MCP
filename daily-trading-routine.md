# Daily Short-Term Trading Routine

> Run after market close (US ET). Takes ~15 minutes on a normal day.

---

## Phase 1 — Market Gate (Must pass before anything else)

### Step 1: Breadth Score
```
/market-breadth-analyzer
```
```powershell
python "d:\skill+mcp\claude-trading-skills\skills\market-breadth-analyzer\scripts\market_breadth_analyzer.py" `
  --detail-url "https://tradermonty.github.io/market-breadth-analysis/market_breadth_data.csv" `
  --summary-url "https://tradermonty.github.io/market-breadth-analysis/market_breadth_summary.csv" `
  --output-dir "d:\skill+mcp\reports"
```

### Step 2: Uptrend Participation
```
/uptrend-analyzer
```
```powershell
python "d:\skill+mcp\claude-trading-skills\skills\uptrend-analyzer\scripts\analyze_uptrend.py" `
  --output-dir "d:\skill+mcp\reports"
```

### Gate Decision

| Breadth | Uptrend | Action |
|---------|---------|--------|
| ≥ 60    | ≥ 60    | ✅ Proceed to Phase 2 |
| 40–59   | any     | ⚠️ Watchlist only, no new entries |
| < 40    | any     | 🛑 Stop. Capital preservation mode. |

> On watchlist-only / capital-preservation days, run `/portfolio-review` to manage existing positions instead of hunting new ones.

---

## Phase 2 — Find Candidates (Only if gate passed)

### Step 3: Momentum Burst Screener
```
/stockbee-momentum-burst-screener
```
```powershell
$env:FMP_API_KEY = "your-key-here"
$symbols = @(
  "AAPL","MSFT","NVDA","AMZN","GOOGL","META","TSLA","AVGO","AMD",
  "PLTR","SMCI","MSTR","COIN","HOOD","RKLB","SOFI","CRWD","NET",
  "DDOG","UBER","SHOP","SQ","PYPL","NFLX","MU","QCOM","ORCL",
  "CRM","ADBE","NOW","PANW","FTNT","APP","RBLX","MARA","RIOT"
)
python "d:\skill+mcp\claude-trading-skills\skills\stockbee-momentum-burst-screener\scripts\screen_momentum_burst.py" `
  --symbols @symbols `
  --output-dir "d:\skill+mcp\reports"
```

### Reading the Results

- **ACTIONABLE_DAY1** → proceed to Phase 3 immediately
- **MANUAL_REVIEW** → check chart before deciding
- **WATCH_ONLY** → add to watchlist, wait for follow-through tomorrow
- **REJECTED** → ignore

---

## Phase 3 — Validate Candidates (Per symbol, A/A- only)

### Step 4: Chart Analysis
```
/technical-analyst
```
Paste a **weekly chart screenshot** of the candidate. Ask for:
- Trend direction + strength
- Key support / resistance
- 2-3 probability-weighted scenarios with price targets

✅ Proceed if chart confirms the breakout direction  
❌ Skip if chart is extended, in downtrend, or shows distribution

> Note: the `ashare_data.py kline` auto-fetch is **A股 only**. US charts still need a screenshot (FMP from Phase 2 has the price history if you'd rather script it later).
>
> Optional enhancements: run `/quality-screen` on survivors to drop low-quality names; `/news-pulse` to attribute a candidate's spike before chasing.

### Step 5: Loss Limit Check
```
/drawdown-circuit-breaker
```
Confirm you haven't hit weekly/monthly loss limits before sizing.

### Step 6: Position Size
```
/position-sizer
```
```powershell
python "d:\skill+mcp\claude-trading-skills\skills\position-sizer\scripts\position_sizer.py" `
  --entry 155.00 `
  --stop 148.50 `
  --account-size 100000 `
  --risk-pct 1.0
```
Replace entry/stop/account with your actual numbers.

### Step 7: Pre-Trade Gate
```
/pre-trade-discipline-gate
```
Run before placing the order. Blocks revenge trades, oversizing, and regime-blocked entries.

---

## Phase 4 — Post-Market Journal (Every closed trade)

### Step 8: Trade Postmortem
```
/signal-postmortem
```
For every closed trade: what triggered entry, what happened, what you'd do differently.

### Step 9: Memory Update
```
/trader-memory-core
```
Log the trade into your journal. Builds your personal edge database over time.

---

## Quick Reference — Score Thresholds

| Score | Zone | Max New Positions |
|-------|------|-------------------|
| 80–100 | Strong | Full size, up to 3 new |
| 60–79 | Healthy | Normal, up to 2 new |
| 40–59 | Neutral | 0 new, manage existing |
| 0–39 | Weak/Critical | Exit or hold cash |

---

## Skill Invocation Summary

| Phase | Claude Skill | Script |
|-------|-------------|--------|
| Gate | `/market-breadth-analyzer` | `market_breadth_analyzer.py` |
| Gate | `/uptrend-analyzer` | `analyze_uptrend.py` |
| Screen | `/stockbee-momentum-burst-screener` | `screen_momentum_burst.py` |
| Validate | `/technical-analyst` | _(chart image, no script)_ |
| Risk | `/drawdown-circuit-breaker` | _(reads state files)_ |
| Size | `/position-sizer` | `position_sizer.py` |
| Discipline | `/pre-trade-discipline-gate` | _(checklist file)_ |
| Journal | `/signal-postmortem` | _(offline)_ |
| Journal | `/trader-memory-core` | `trader_memory_cli.py` |
