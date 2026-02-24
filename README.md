# 🤖 AI Trading Agent

**Turn your trading ideas into executable strategies — using natural language.**

> You describe your logic. AI structures it. Scripts execute it. 24/7. No emotions.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

---

## The Problem

A typical trader spends **10 hours/day** watching markets. Time breakdown:

| Activity | Hours | What it really is |
|----------|-------|-------------------|
| Check overnight markets | 1h | Data transfer |
| Watch screens + news | 5-6h | Information filtering |
| Post-market review | 1-2h | Data organization |
| Check overseas markets | 1h | Data transfer |
| **Actual thinking & decisions** | **<1h** | **Value creation** |

**80% of your time is moving data. Less than 20% is thinking.**

Meanwhile:
- Goldman Sachs went from 600 traders (2000) to 2 (2024)
- Citadel Securities: $3.15M revenue per employee — 10x traditional brokerages
- Your brain can track 3-4 variables. Markets have hundreds.

## The Solution

AI Trading Agent is a **pipeline** that transforms natural language trading ideas into executable, backtestable strategy scripts.

```
Your Idea → AI Structuring → Strategy Script → Backtest → Paper Trade → Live
```

**Core principle: AI never makes decisions. You do. AI standardizes your decisions.**

```
You say: "Long BTC when RSI < 30 and exchange outflow > 5000 BTC, 
          scale in 3 batches, stop loss at 8%"

AI generates:
┌─────────────────────────────────────────┐
│  IF RSI(BTC, 1D) < 30                  │
│  AND exchange_netflow(24h) < -5000      │
│  THEN:                                  │
│    → Enter 3 batches × 10% portfolio    │
│    → Stop loss: entry_price × 0.92      │
│    → Take profit: +15% (half), +30%     │
└─────────────────────────────────────────┘
```

The **script** executes trades. Not the LLM. 100% deterministic. White box, not black box.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI TRADING AGENT                          │
├──────────┬──────────┬──────────┬──────────┬────────────────┤
│  📊 Data │ 🧠 Strat │ ⚡ Exec  │ 📈 Back  │ 🔔 Monitor    │
│  Layer   │  Layer   │  Layer   │  test    │    Layer       │
├──────────┼──────────┼──────────┼──────────┼────────────────┤
│ Market   │ NL→Logic │ 24/7 Bot │ Historical│ Alerts        │
│ On-chain │ AI Parse │ Exchange │ Validate │ Dashboard      │
│ Macro    │ Rule Tree│ Paper/   │ Walk-fwd │ Weekly Review  │
│ Sentiment│ Backtest │ Live     │ Stats    │ Auto-optimize  │
└──────────┴──────────┴──────────┴──────────┴────────────────┘
```

### The 7-Stage Pipeline

| Stage | Purpose | What Happens |
|-------|---------|-------------|
| 1. **Collect** | Data ingestion | Market, on-chain, macro, sentiment — 24/7 |
| 2. **Synthesize** | Idea generation | AI reads all data, surfaces trade setups |
| 3. **Structure** | NL → Logic | Your words become formal strategy rules |
| 4. **Generate** | Logic → Code | Strategy tree becomes executable script |
| 5. **Backtest** | Validate | Run against historical data |
| 6. **Paper** | Simulate | Real-time execution, fake money |
| 7. **Live** | Deploy | Real money, circuit breakers enabled |

## Quick Start

### Installation

```bash
git clone https://github.com/jjjjeerryyyy/ai-trading-agent.git
cd ai-trading-agent
pip install -r requirements.txt
cp .env.example .env  # Add your API keys
```

### 1. Describe Your Strategy

```bash
python -m src.strategy.builder --describe
```

```
📝 Describe your trading strategy in plain English:

> Long BTC when daily RSI drops below 30 and exchange net outflow 
> exceeds 5000 BTC over 48 hours. Scale in with 3 batches, each 
> 10% of portfolio. Stop loss at 8% below average entry. Take 
> profit: close half at +15%, rest at +30%.
```

### 2. AI Generates Strategy Tree

```yaml
# Auto-generated: strategies/btc_fear_accumulation.yaml
strategy:
  name: btc_fear_accumulation_v1
  asset: BTC/USDT
  timeframe: 1D

  entry:
    conditions:
      - indicator: RSI
        params: { period: 14 }
        operator: "<"
        value: 30
      - indicator: exchange_netflow
        params: { asset: BTC, hours: 48 }
        operator: "<"
        value: -5000
    logic: AND

  position:
    type: scaled_entry
    batches: 3
    size_per_batch: "10%"
    interval: 4h

  risk:
    stop_loss:
      type: percentage
      value: 8%
      reference: average_entry

  take_profit:
    - level: 15%
      action: close_50%
    - level: 30%
      action: close_remaining

  filters:
    - no_entry_within: 24h_of_FOMC
```

### 3. Review & Backtest

```bash
# Review the generated strategy
python -m src.strategy.review strategies/btc_fear_accumulation.yaml

# Backtest against historical data
python -m src.backtest.run strategies/btc_fear_accumulation.yaml \
  --start 2023-01-01 \
  --end 2025-12-31 \
  --initial-capital 100000
```

Output:
```
══════════════════════════════════════════
  BACKTEST RESULTS: btc_fear_accumulation_v1
══════════════════════════════════════════
  Period:           2023-01-01 → 2025-12-31
  Total Return:     +142.3%
  Max Drawdown:     -11.8%
  Sharpe Ratio:     2.14
  Win Rate:         68.2% (15/22 trades)
  Profit Factor:    3.21
  Avg Trade:        +6.5%
  Avg Hold Time:    4.2 days
══════════════════════════════════════════
```

### 4. Paper Trade

```bash
python -m src.execution.run strategies/btc_fear_accumulation.yaml --mode paper
```

### 5. Go Live (when ready)

```bash
python -m src.execution.run strategies/btc_fear_accumulation.yaml --mode live \
  --capital-pct 10  # Start with 10% of intended capital
```

## Data Sources

| Source | Type | API |
|--------|------|-----|
| Binance, Coinbase, OKX | Market data (OHLCV, orderbook) | CCXT |
| Glassnode | On-chain metrics | REST API |
| Alternative.me | Fear & Greed Index | Free API |
| FRED | Macro indicators (DXY, yields) | Free API |
| CoinGecko | Market overview | Free API |
| Custom NLP | Social sentiment | Built-in |

## Strategy Examples

### Mean Reversion
```
"Buy BTC when it drops more than 10% in 24 hours and RSI is below 25.
 Sell when RSI crosses above 50 or after 7 days, whichever comes first.
 Stop loss at 5%."
```

### Trend Following
```
"Long BTC when 20-day MA crosses above 50-day MA and volume is 
 above 20-day average. Trail stop at 2x ATR. No entry if Fear & 
 Greed is above 80."
```

### Multi-Signal Confluence
```
"Enter long when at least 3 of these 4 conditions are true:
 1. RSI(4h) < 35
 2. Exchange net outflow > 3000 BTC in 24h  
 3. Fear & Greed < 30
 4. BTC is above 200-day MA
 Scale in 2 batches. Risk 3% per trade."
```

## Safety Features

### Circuit Breakers
```python
CIRCUIT_BREAKERS = {
    'max_daily_loss': -0.03,        # Halt if down 3% in a day
    'max_weekly_loss': -0.07,       # Halt if down 7% in a week
    'max_drawdown': -0.15,          # Kill switch at 15% drawdown
    'max_consecutive_losses': 5,     # Pause after 5 losses
    'max_position_size': 0.10,      # Never >10% on one trade
}
```

### Human-in-the-Loop
Every stage keeps you in control:
- AI collects data → **you decide** what matters
- AI generates ideas → **you decide** which to pursue
- AI structures strategies → **you review** every rule
- AI writes code → **you audit** every line
- AI executes trades → **your rules**, 100% deterministic
- AI reviews performance → **you approve** any changes

## Weekly Auto-Review

The system generates a weekly performance review:

```markdown
## Weekly Review — 2026-02-24

### Performance
- Trades: 4 | Win rate: 75% | Net P&L: +4.2%
- Max drawdown: -1.8%

### What Worked
- RSI + netflow combo: 3/3 successful entries

### What Didn't Work  
- 1 stop hit: BTC correlated with NASDAQ selloff (not in model)

### Suggested Adjustments
1. Add filter: skip entry when NASDAQ RSI < 35
2. Tighten stop from 8% → 6% in high-correlation periods

### Action Required: [APPROVE] [REJECT] [MODIFY]
```

## Tech Stack

| Component | Tool |
|-----------|------|
| Exchange connectivity | CCXT |
| AI/LLM | Claude API / GPT-4 / DeepSeek |
| Backtesting engine | backtrader / vectorbt |
| Data storage | SQLite / TimescaleDB |
| Scheduling | APScheduler / cron |
| Monitoring | Telegram alerts / Grafana |
| Agent framework | OpenClaw (optional) |

## Project Structure

```
ai-trading-agent/
├── src/
│   ├── data/           # Data collection & feeds
│   │   ├── market.py       # OHLCV, orderbook via CCXT
│   │   ├── onchain.py      # Exchange flows, whale tracking
│   │   ├── macro.py        # CPI, FOMC, DXY, yields
│   │   ├── sentiment.py    # Fear/Greed, social signals
│   │   └── aggregator.py   # Multi-source combiner
│   ├── strategy/       # Strategy building
│   │   ├── builder.py      # NL → strategy tree (AI-powered)
│   │   ├── parser.py       # YAML strategy parser
│   │   ├── validator.py    # Rule validation
│   │   └── review.py       # Human review interface
│   ├── backtest/       # Backtesting engine
│   │   ├── engine.py       # Core backtest runner
│   │   ├── metrics.py      # Performance calculations
│   │   └── report.py       # Report generation
│   ├── execution/      # Live/paper trading
│   │   ├── runner.py       # Main execution loop
│   │   ├── orders.py       # Order management
│   │   └── circuit.py      # Circuit breakers
│   └── monitoring/     # Alerts & reviews
│       ├── alerts.py       # Telegram/webhook alerts
│       ├── dashboard.py    # Performance dashboard
│       └── review.py       # Weekly auto-review
├── strategies/         # Your strategy YAML files
├── examples/           # Example strategies
├── tests/              # Test suite
├── docs/               # Documentation
├── .env.example        # Environment template
├── requirements.txt
└── README.md
```

## Contributing

This started as a personal project — my notes from going down the rabbit hole of algorithmic trading as an AI engineer, not a quant.

If you find bugs, have ideas, or just want to chat about AI + trading, feel free to:
- Open an issue
- Submit a PR
- Star ⭐ if this is useful

## Disclaimer

This software is for educational and research purposes only. It is NOT financial advice. Trading cryptocurrencies involves substantial risk of loss. Past performance (including backtests) does not guarantee future results. Always do your own research and never risk money you can't afford to lose.

## License

MIT — do whatever you want with it.

---

*Built by [@jjjjeerryyyy](https://x.com/jjjjeerryyyy) — 10 years in AI, still learning to trade.*
