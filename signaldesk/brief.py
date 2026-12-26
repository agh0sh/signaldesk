"""Per-stock research brief generator. Horizon-aware, explainable,
explicitly not financial advice."""
from __future__ import annotations
from .providers import fetch_history, fetch_news, PrivateCompanyError, DataUnavailableError
from .technicals import analyze_technicals
from .ml import ml_signal
from .beginner import beginner_brief

DISCLAIMER = ("SignalDesk is a research tool that synthesizes public data. "
              "It is not financial advice and cannot predict prices. "
              "Verify independently before making any investment decision.")

def build_brief(ticker: str, horizon: str = "long") -> dict:
    try:
        h = fetch_history(ticker)
    except PrivateCompanyError as e:
        b = {"ticker": ticker.upper(), "private": True, "error": str(e),
             "disclaimer": DISCLAIMER}
        b["beginner"] = beginner_brief(b)
        return b
    except DataUnavailableError as e:
        b = {"ticker": ticker.upper(), "error": str(e), "disclaimer": DISCLAIMER}
        b["beginner"] = beginner_brief(b)
        return b
    tech = analyze_technicals(h)
    news = fetch_news(ticker)
    ml = ml_signal(h, horizon)
    catalysts = [n for n in news if n["catalysts"]]
    binary = any(k in " ".join(n["title"].lower() for n in news)
                 for k in ("phase 3", "phase iii", "fda", "readout", "trial"))
    score, reasons = _score(tech, ml, catalysts, horizon)
    brief = {
        "ticker": h.ticker, "horizon": horizon, "as_of": tech["date"],
        "source": h.source, "snapshot": tech,
        "fundamentals": _fundamentals(h),
        "news": news, "catalyst_headlines": catalysts,
        "binary_catalyst_profile": binary,
        "ml_signal": ml,
        "signal_score": score, "signal_label": _label(score),
        "thesis_points": reasons,
        "scenarios": _scenarios(tech, binary, horizon),
        "zones": _zones(tech),
        "risks": _risks(tech, binary, horizon),
        "chart": {"dates": h.dates[-180:], "close": [round(c, 2) for c in h.close[-180:]]},
        "disclaimer": DISCLAIMER,
    }
    brief["beginner"] = beginner_brief(brief)
    brief["markdown"] = to_markdown(brief)
    return brief

def _fundamentals(h):
    m = h.meta or {}
    keys = {"shortName": "name", "sector": "sector", "industry": "industry",
            "marketCap": "market_cap", "trailingPE": "trailing_pe",
            "forwardPE": "forward_pe", "beta": "beta",
            "profitMargins": "profit_margins", "revenueGrowth": "revenue_growth",
            "totalCash": "total_cash", "totalDebt": "total_debt"}
    out = {v: m[k] for k, v in keys.items() if m.get(k) is not None}
    if m.get("exchange"): out["exchange"] = m["exchange"]
    if not out.get("name"):
        out["note"] = ("Fundamentals unavailable from current provider; "
                       "price/technical/news analysis only.")
    return out

def _score(tech, ml, catalysts, horizon):
    """Transparent weighted score 0-100. Weights shift by horizon."""
    pts, reasons = 50.0, []
    w = {"short": 1.3, "long": 0.8}[horizon]
    if tech["above_sma50"]: pts += 6*w; reasons.append("Trading above its 50-day average (near-term uptrend)")
    else: pts -= 6*w; reasons.append("Trading below its 50-day average (near-term downtrend)")
    if tech["golden_cross"]: pts += 5; reasons.append("50-day above 200-day average (longer-term uptrend structure)")
    rsi = tech["rsi_14"]
    if rsi is not None:
        if rsi > 70: pts -= 6*w; reasons.append(f"RSI {rsi} — overbought territory, pullback risk")
        elif rsi < 30: pts += 5*w; reasons.append(f"RSI {rsi} — oversold, mean-reversion setup")
        else: reasons.append(f"RSI {rsi} — neutral momentum")
    if tech["macd_histogram"] and tech["macd_histogram"] > 0:
        pts += 4*w; reasons.append("MACD histogram positive (momentum rising)")
    else:
        pts -= 4*w; reasons.append("MACD histogram negative (momentum fading)")
    if ml.get("available"):
        pts += (ml["prob_up"]-0.5) * 24
        reasons.append(f"ML model: {ml['prob_up']:.0%} probability of up-move over "
                       f"{ml['horizon_days']} trading days "
                       f"(backtest accuracy {ml['backtest_accuracy']}, naive {ml['naive_baseline']})")
    if catalysts:
        reasons.append(f"{len(catalysts)} recent catalyst headline(s): " +
                       "; ".join(sorted({c for n in catalysts for c in n['catalysts']})))
    if tech["pct_from_52w_high"] is not None and tech["pct_from_52w_high"] < -40:
        pts -= 5; reasons.append(f"{abs(tech['pct_from_52w_high']):.0f}% below 52-week high — deep drawdown, find out why before averaging down")
    return max(0, min(100, round(pts))), reasons

def _label(score):
    return ("constructive" if score >= 65 else "cautious" if score <= 35 else "mixed")

def _scenarios(tech, binary, horizon):
    p = tech["price"]
    if binary:
        return {
            "bull": "Positive catalyst readout/approval: binary names often re-rate "
                    "violently upward (30-100%+ moves are common in small-cap biotech).",
            "bear": "Negative or delayed readout: downside is equally violent; "
                    "financing risk rises and the thesis can go to near-zero.",
            "base": "No readout yet: stock trades on cash runway, enrollment updates, "
                    "and sector sentiment. Position size for the binary outcome, not the chart.",
        }
    return {
        "bull": f"Momentum continues; reclaim/hold above resistance {tech['resistance_60d']} "
                f"opens room toward 52-week high {tech['high_52w']}.",
        "bear": f"Loss of support {tech['support_60d']} signals trend break; "
                f"next reference is the 52-week low zone {tech['low_52w']}.",
        "base": "Range-bound between support and resistance until a catalyst "
                "(earnings, guidance, macro) forces a direction.",
    }

def _zones(tech):
    return {"support_60d": tech["support_60d"], "resistance_60d": tech["resistance_60d"],
            "note": "Zones are recent-range reference levels for planning entries/exits "
                    "and invalidation, not price targets."}

def _risks(tech, binary, horizon):
    risks = ["Single-name concentration risk; earnings and macro events can gap the stock overnight."]
    if tech["volatility_30d_ann_pct"] and tech["volatility_30d_ann_pct"] > 60:
        risks.append(f"High volatility ({tech['volatility_30d_ann_pct']:.0f}% annualized) — size accordingly.")
    if binary:
        risks.append("Binary catalyst: outcome is closer to a coin flip than a trend; "
                     "options markets price this in — check implied volatility before trading it.")
    if horizon == "short":
        risks.append("Short-horizon technical signals decay fast and backtest edge is thin; "
                     "transaction costs and slippage matter.")
    return risks

def to_markdown(b: dict) -> str:
    t, s = b["ticker"], b["snapshot"]
    lines = [f"# {t} — SignalDesk brief ({b['horizon']} horizon, as of {b['as_of']})",
             f"**Price:** ${s['price']}  ·  **Signal score:** {b['signal_score']}/100 "
             f"({b['signal_label']})  ·  **Source:** {b['source']}", "",
             "## Thesis points"] + [f"- {r}" for r in b["thesis_points"]] + [
             "", "## Technical picture",
             f"- 1d {s['change_1d_pct']}% · 1m {s['change_1m_pct']}% · 1y {s['change_1y_pct']}%",
             f"- RSI(14) {s['rsi_14']} · MACD hist {s['macd_histogram']} · "
             f"SMA50 {s['sma_50']} · SMA200 {s['sma_200']}",
             f"- Support {s['support_60d']} · Resistance {s['resistance_60d']} · "
             f"52w range {s['low_52w']}–{s['high_52w']} ({s['pct_from_52w_high']}% from high)",
             "", "## Scenarios",
             f"- **Bull:** {b['scenarios']['bull']}",
             f"- **Bear:** {b['scenarios']['bear']}",
             f"- **Base:** {b['scenarios']['base']}", "", "## Risks"] + \
            [f"- {r}" for r in b["risks"]]
    if b["catalyst_headlines"]:
        lines += ["", "## Catalyst headlines"] + \
                 [f"- {n['title']}" for n in b["catalyst_headlines"][:6]]
    lines += ["", f"_{b['disclaimer']}_"]
    return "\n".join(lines)
