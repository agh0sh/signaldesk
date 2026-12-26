# SignalDesk

**A stock research assistant that synthesizes price action, technicals, public
news catalysts, and an honestly-backtested ML signal into a per-stock brief.**

Enter the tickers you're considering — say NVDA (large-cap momentum), VKTX
(Viking Therapeutics, a binary biotech catalyst name), and Figure AI (private;
SignalDesk explains why it can't be analyzed instead of hallucinating a price) —
pick a horizon, and get a structured brief: thesis points, technical picture,
bull/bear/base scenarios, support/resistance zones, risks, and catalyst
headlines. Short-term mode weights momentum and news; long-term mode weights
trend structure and catalysts.

> ⚠️ **Research tool, not financial advice.** SignalDesk cannot predict prices,
> and it says so in every brief. The ML signal's backtest is published below —
> read it before trusting any single probability it prints.

## v2: Beginner Mode 🌱

Most people think stocks are Wolf of Wall Street. They're not — buying is a
few clicks in an app. The hard part is understanding what you're buying and
not hurting yourself. So Beginner Mode (the default view) translates every
brief into plain English:

- **What this company actually does** — one or two sentences. Curated for
  well-known tickers, sector/industry data otherwise, and an honest
  "we don't know — that's a yellow flag" when data is missing. Never invented.
- **What you'd be buying** — a slice of the company, share price in everyday
  terms, fractional shares explained.
- **🎢 How bumpy is this ride?** — a traffic-light risk meter from recent
  volatility, including a plain-words bad-month estimate. Binary catalyst
  names (drug trials etc.) are called what they are: a coin flip.
- **What could go wrong** — top risks in plain English, no jargon.
- **🧮 Money calculator** — "what if I put in $500?" → shares you'd get and a
  scenarios table (halves / −20% / +20% / doubles) in dollars, plus
  position-size guardrails (single stocks under ~5–10% of savings).
- **🐢 Slow-and-steady simulator** — dollar-cost averaging with an assumed
  return slider, clearly labeled hypothetical.
- **✅ Before you buy checklist** — interactive mirror: understand it? money
  you won't need for 3+ years? emergency fund? buying on hype? would you hold
  through a 30% drop?
- **🚩 Scam red flags** — guaranteed returns, DM tips, doubling offers, urgency.
- **🌱 Start here path** — index funds/ETFs as the boring default core vs
  single stocks as spice (examples described generically, not recommended),
  and how buying actually works step by step: brokerage → fund → ticker →
  market vs limit order.
- **📖 Tap-to-define glossary** — ticker, share, market cap, earnings,
  dividend, volatility, ETF, index fund, and friends.

Advanced mode keeps the full v1 brief (technicals, ML probability, scenarios).
The ML honesty carries over: beginner copy explicitly says the model was
right about as often as guessing "stocks usually go up."

New API endpoints: `GET /api/beginner`, `POST /api/calculator`,
`POST /api/dca`, `POST /api/checklist`. Every brief now includes a
`beginner` field.

## The honest backtest

Walk-forward evaluation (train on past, test on the next chunk, roll forward,
5 folds) on a 16-ticker basket, 5 years of daily data, technical features only:

| Horizon | Model | Accuracy | Naive "always up" | Samples |
|---|---|---|---|---|
| Short (5 trading days) | Logistic regression | **53.4%** | 53.5% | 3,328 |
| Long (60 trading days) | Random forest | **61.0%** | 61.0% | 3,152 |

Translation: at these horizons, technical features carry almost no directional
edge over just assuming stocks drift up — which is exactly what market
efficiency predicts. SignalDesk keeps the ML signal because a calibrated
probability with a published error rate is still useful context next to
technicals and catalysts, and because *showing* the backtest is the difference
between a research tool and a stock-prediction scam. Model selection
(logistic vs random forest vs gradient boosting) was also done walk-forward.

## Architecture

```mermaid
flowchart LR
    UI[Web UI / CLI] --> API[FastAPI]
    API --> Brief[Brief generator<br/>horizon-aware scoring]
    Brief --> Providers[Provider chain + cache]
    Providers --> Yahoo[Yahoo chart API]
    Providers --> YF[yfinance fallback]
    Providers --> Stooq[Stooq fallback]
    Providers --> RSS[Yahoo Finance RSS<br/>catalyst headlines]
    Brief --> Tech[Technicals<br/>RSI · MACD · SMA · volatility]
    Brief --> ML[ML signal<br/>walk-forward backtested]
```

## Quickstart

```bash
pip install -r requirements-dev.txt
python -m signaldesk.cli brief NVDA VKTX --horizon long
python -m signaldesk.cli serve        # http://127.0.0.1:8000
python scripts/train.py               # retrain + re-backtest (optional; model ships in repo)
pytest -q
```

## What a brief contains

- **Signal score (0–100)** from a transparent, horizon-weighted rule set —
  every point is explained in the thesis list, no black box
- **Technical picture**: returns, RSI, MACD, SMA 20/50/200 structure,
  volatility, 52-week position, volume trend
- **ML probability** of an up-move over 5 or 60 trading days, printed next to
  its backtest accuracy and the naive baseline
- **Scenarios**: bull/bear/base, with special handling for binary catalyst
  names (FDA/Phase 3 readouts) where position sizing matters more than charts
- **Zones**: 60-day support/resistance as planning references, not price targets
- **Catalyst headlines** from public RSS, tagged (earnings, FDA, trial, deal…)
- **Private-company handling**: Figure AI, OpenAI, etc. get a clear explanation

## Data sources

Public data only. Prices: Yahoo Finance chart API, with yfinance and Stooq as
fallbacks behind a provider abstraction, disk-cached. News: Yahoo Finance RSS.
Fundamentals appear when the active provider supplies them (yfinance);
otherwise the brief says so rather than inventing numbers.

## Limitations

- Technical-only ML features; no fundamentals, options flow, or sentiment model yet
- Headline tagging is keyword-based, not NLP sentiment
- Earnings dates depend on provider availability
- Support/resistance is recent-range based, not volume-profile based
- Past backtest performance does not guarantee anything; see table above

## Roadmap

- Fundamentals + earnings calendar via a keyed provider
- News sentiment scoring and catalyst calendar extraction
- Watchlists with scheduled brief regeneration
- Portfolio-level correlation / concentration view

## Deployment

Vercel-ready: `app/main.py` FastAPI entrypoint, `vercel.json`, slim runtime
requirements. The trained model ships as a compressed base64 artifact
(~430 KB) so git-based deploys include it.

---

Built by [Aaron Ghosh](https://github.com/agh0sh) — CS @ UF, AI & cybersecurity.
