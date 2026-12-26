"""Technical indicators, pure stdlib math on price lists."""
from __future__ import annotations
import math, statistics

def sma(values, n):
    return [None]*(n-1) + [sum(values[i-n+1:i+1])/n for i in range(n-1, len(values))]

def ema(values, n):
    k = 2/(n+1); out = [values[0]]
    for v in values[1:]: out.append(v*k + out[-1]*(1-k))
    return out

def rsi(close, n=14):
    if len(close) <= n: return None
    gains, losses = [], []
    for i in range(1, len(close)):
        d = close[i]-close[i-1]
        gains.append(max(d, 0)); losses.append(max(-d, 0))
    ag, al = sum(gains[:n])/n, sum(losses[:n])/n
    for i in range(n, len(gains)):
        ag = (ag*(n-1)+gains[i])/n; al = (al*(n-1)+losses[i])/n
    if al == 0: return 100.0
    return 100 - 100/(1 + ag/al)

def macd(close):
    e12, e26 = ema(close, 12), ema(close, 26)
    line = [a-b for a, b in zip(e12, e26)]
    signal = ema(line, 9)
    return line[-1], signal[-1], line[-1]-signal[-1]

def pct_change(values, n):
    if len(values) <= n or values[-n-1] == 0: return None
    return (values[-1]/values[-n-1] - 1) * 100

def volatility(close, n=30):
    rets = [math.log(close[i]/close[i-1]) for i in range(max(1, len(close)-n), len(close))]
    if len(rets) < 5: return None
    return statistics.pstdev(rets) * math.sqrt(252) * 100

def analyze_technicals(h) -> dict:
    c, v = h.close, h.volume
    s20, s50, s200 = sma(c, 20), sma(c, 50), sma(c, min(200, len(c)))
    m_line, m_sig, m_hist = macd(c)
    recent = c[-60:]
    support, resistance = min(recent), max(recent)
    hi52 = h.meta.get("fifty_two_week_high") or max(c[-252:])
    lo52 = h.meta.get("fifty_two_week_low") or min(c[-252:])
    vol_recent = sum(v[-10:])/max(1, len(v[-10:]))
    vol_prior = sum(v[-40:-10])/max(1, len(v[-40:-10]))
    return {
        "price": round(c[-1], 2), "date": h.dates[-1],
        "change_1d_pct": _r(pct_change(c, 1)), "change_5d_pct": _r(pct_change(c, 5)),
        "change_1m_pct": _r(pct_change(c, 21)), "change_3m_pct": _r(pct_change(c, 63)),
        "change_1y_pct": _r(pct_change(c, 252)),
        "rsi_14": _r(rsi(c)), "macd": _r(m_line, 3), "macd_signal": _r(m_sig, 3),
        "macd_histogram": _r(m_hist, 3),
        "sma_20": _r(s20[-1]), "sma_50": _r(s50[-1]), "sma_200": _r(s200[-1]),
        "above_sma50": bool(s50[-1] and c[-1] > s50[-1]),
        "above_sma200": bool(s200[-1] and c[-1] > s200[-1]),
        "golden_cross": bool(s50[-1] and s200[-1] and s50[-1] > s200[-1]),
        "volatility_30d_ann_pct": _r(volatility(c)),
        "support_60d": round(support, 2), "resistance_60d": round(resistance, 2),
        "high_52w": round(hi52, 2), "low_52w": round(lo52, 2),
        "pct_from_52w_high": _r((c[-1]/hi52-1)*100),
        "position_in_52w_range_pct": _r((c[-1]-lo52)/(hi52-lo52)*100) if hi52 > lo52 else None,
        "volume_trend_ratio": _r(vol_recent/vol_prior, 2) if vol_prior else None,
        "avg_volume_30d": int(sum(v[-30:])/max(1, len(v[-30:]))),
    }

def _r(x, nd=2):
    return round(x, nd) if isinstance(x, (int, float)) and x is not None else None

def feature_row(close, volume, i):
    """ML features at index i using only data up to i."""
    c, v = close[:i+1], volume[:i+1]
    if len(c) < 210: return None
    s20, s50, s200 = sma(c, 20)[-1], sma(c, 50)[-1], sma(c, 200)[-1]
    _, _, hist = macd(c)
    return [
        pct_change(c, 5) or 0, pct_change(c, 21) or 0, pct_change(c, 63) or 0,
        rsi(c) or 50, hist / c[-1] * 100,
        (c[-1]/s20-1)*100, (c[-1]/s50-1)*100, (c[-1]/s200-1)*100,
        (s50/s200-1)*100, volatility(c) or 0,
        (sum(v[-10:])/10) / max(1, sum(v[-40:-10])/30),
        (c[-1]-min(c[-60:])) / max(1e-9, max(c[-60:])-min(c[-60:])),
    ]

FEATURE_NAMES = ["ret_5d", "ret_21d", "ret_63d", "rsi_14", "macd_hist_pct",
                 "dist_sma20", "dist_sma50", "dist_sma200", "sma50_vs_200",
                 "volatility", "volume_ratio", "range_position"]
