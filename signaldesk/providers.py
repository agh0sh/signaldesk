"""Market data providers with fallback chain + disk cache.

Primary: Yahoo Finance chart API (stdlib urllib, no key).
Fallbacks: yfinance (if installed), Stooq CSV.
News: Yahoo Finance RSS per ticker (public headlines only).
"""
from __future__ import annotations
import csv, io, json, os, re, time, urllib.request, xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

CACHE = Path(os.environ.get("SIGNALDESK_CACHE", Path(__file__).parent / ".cache"))
UA = {"User-Agent": "Mozilla/5.0 (SignalDesk research tool)"}
PRIVATE_COMPANIES = {"FIGURE": "Figure AI", "FIGUREAI": "Figure AI",
                     "FIGURE AI": "Figure AI", "OPENAI": "OpenAI",
                     "SPACEX": "SpaceX", "ANTHROPIC": "Anthropic", "STRIPE": "Stripe"}

@dataclass
class PriceHistory:
    ticker: str
    dates: list[str]; open: list[float]; high: list[float]
    low: list[float]; close: list[float]; volume: list[float]
    meta: dict = field(default_factory=dict)
    source: str = ""

class PrivateCompanyError(Exception):
    pass
class DataUnavailableError(Exception):
    pass

def _get(url: str, timeout=20) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def _cache_path(key: str) -> Path:
    return CACHE / (re.sub(r"[^A-Za-z0-9_.-]", "_", key) + ".json")

def _cached(key: str, ttl=3600):
    p = _cache_path(key)
    if p.exists() and time.time() - p.stat().st_mtime < ttl:
        try: return json.loads(p.read_text())
        except Exception: return None
    return None

def _store(key: str, data) -> None:
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        _cache_path(key).write_text(json.dumps(data))
    except Exception:
        pass

def normalize_ticker(raw: str) -> str:
    t = raw.strip().upper().replace(" ", "")
    if t in PRIVATE_COMPANIES or raw.strip().upper() in PRIVATE_COMPANIES:
        name = PRIVATE_COMPANIES.get(t) or PRIVATE_COMPANIES.get(raw.strip().upper())
        raise PrivateCompanyError(
            f"{name} is a private company — it has no public ticker, price history, "
            f"or filings to analyze. SignalDesk only covers publicly traded stocks. "
            f"For private names, track funding rounds and product news manually; "
            f"if it IPOs, it becomes analyzable here.")
    return t

def fetch_history(ticker: str, range_: str = "5y") -> PriceHistory:
    ticker = normalize_ticker(ticker)
    key = f"hist_{ticker}_{range_}"
    hit = _cached(key)
    if hit: return PriceHistory(**hit)
    errors = []
    for fn in (_yahoo_chart, _yfinance, _stooq):
        try:
            h = fn(ticker, range_)
            if h and len(h.close) >= 60:
                _store(key, h.__dict__)
                return h
            errors.append(f"{fn.__name__}: insufficient data")
        except Exception as e:
            errors.append(f"{fn.__name__}: {e}")
    raise DataUnavailableError(f"No price data for {ticker} ({'; '.join(errors)})")

def _yahoo_chart(ticker: str, range_: str) -> PriceHistory:
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?range={range_}&interval=1d&includePrePost=false")
    data = json.loads(_get(url))
    result = data["chart"]["result"]
    if not result:
        raise DataUnavailableError(data["chart"].get("error", {}).get("description", "no result"))
    r = result[0]; q = r["indicators"]["quote"][0]
    rows = [(ts, o, h, l, c, v) for ts, o, h, l, c, v in zip(
        r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"])
        if c is not None]
    import datetime as dt
    meta = r.get("meta", {})
    return PriceHistory(
        ticker=ticker,
        dates=[dt.datetime.fromtimestamp(x[0], dt.timezone.utc).strftime("%Y-%m-%d") for x in rows],
        open=[x[1] or x[4] for x in rows], high=[x[2] or x[4] for x in rows],
        low=[x[3] or x[4] for x in rows], close=[x[4] for x in rows],
        volume=[x[5] or 0 for x in rows],
        meta={"exchange": meta.get("fullExchangeName"), "currency": meta.get("currency"),
              "fifty_two_week_high": meta.get("fiftyTwoWeekHigh"),
              "fifty_two_week_low": meta.get("fiftyTwoWeekLow"),
              "regular_market_price": meta.get("regularMarketPrice")},
        source="Yahoo Finance chart API")

def _yfinance(ticker: str, range_: str) -> PriceHistory:
    import yfinance as yf  # optional dependency
    t = yf.Ticker(ticker)
    df = t.history(period=range_, auto_adjust=False)
    if df.empty: raise DataUnavailableError("empty history")
    info = {}
    try:
        i = t.info
        info = {k: i.get(k) for k in ("shortName", "sector", "industry", "marketCap",
                "trailingPE", "forwardPE", "priceToSalesTrailing12Months", "beta",
                "profitMargins", "revenueGrowth", "earningsGrowth", "totalCash",
                "totalDebt", "dividendYield", "fiftyTwoWeekHigh", "fiftyTwoWeekLow")}
    except Exception:
        pass
    return PriceHistory(ticker=ticker,
        dates=[d.strftime("%Y-%m-%d") for d in df.index],
        open=df["Open"].tolist(), high=df["High"].tolist(), low=df["Low"].tolist(),
        close=df["Close"].tolist(), volume=df["Volume"].fillna(0).tolist(),
        meta=info, source="yfinance")

def _stooq(ticker: str, range_: str) -> PriceHistory:
    raw = _get(f"https://stooq.com/q/d/l/?s={ticker.lower()}.us&i=d").decode()
    rows = list(csv.DictReader(io.StringIO(raw)))
    if len(rows) < 60: raise DataUnavailableError("stooq: too few rows")
    rows = rows[-1260:]
    return PriceHistory(ticker=ticker, dates=[r["Date"] for r in rows],
        open=[float(r["Open"]) for r in rows], high=[float(r["High"]) for r in rows],
        low=[float(r["Low"]) for r in rows], close=[float(r["Close"]) for r in rows],
        volume=[float(r["Volume"] or 0) for r in rows], meta={}, source="Stooq")

CATALYST_KEYWORDS = ["earnings", "guidance", "fda", "phase 3", "phase iii", "phase 2",
    "trial", "approval", "readout", "launch", "partnership", "acquisition", "merger",
    "buyback", "dividend", "split", "investigation", "lawsuit", "downgrade", "upgrade",
    "price target", "revenue", "forecast", "contract", "deal", "ipo", "offering"]

def fetch_news(ticker: str, limit: int = 12) -> list[dict]:
    ticker = normalize_ticker(ticker)
    key = f"news_{ticker}"
    hit = _cached(key, ttl=1800)
    if hit is not None: return hit
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"
    items = []
    try:
        root = ET.fromstring(_get(url))
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            if not title: continue
            low = title.lower()
            items.append({"title": title, "link": item.findtext("link") or "",
                          "published": item.findtext("pubDate") or "",
                          "catalysts": [k for k in CATALYST_KEYWORDS if k in low]})
            if len(items) >= limit: break
    except Exception:
        items = []
    _store(key, items)
    return items
