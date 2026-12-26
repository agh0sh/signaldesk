import math
from signaldesk.technicals import sma, ema, rsi, macd, pct_change, analyze_technicals
from signaldesk.providers import PriceHistory, normalize_ticker, PrivateCompanyError, _stooq
from signaldesk.brief import build_brief
import signaldesk.brief as brief_mod
import pytest

def test_sma_ema():
    assert sma([1,2,3,4],2)==[None,1.5,2.5,3.5]
    assert ema([10,10,10],5)==[10,10,10]

def test_rsi_extremes():
    assert rsi(list(range(1,60)))==100.0
    assert rsi(list(range(60,1,-1)))<5

def test_macd_flat():
    line,sig,hist=macd([100]*60)
    assert abs(line)<1e-9 and abs(hist)<1e-9

def test_pct_change():
    assert pct_change([100,110],1)==pytest.approx(10)

def fake_history(ticker="TEST"):
    close=[100+10*math.sin(i/15)+i*0.05 for i in range(400)]
    return PriceHistory(ticker=ticker,dates=[f"2025-01-{(i%28)+1:02d}" for i in range(400)],
        open=close,high=[c*1.01 for c in close],low=[c*0.99 for c in close],
        close=close,volume=[1_000_000+i*1000 for i in range(400)],
        meta={"exchange":"NASDAQ"},source="test")

def test_analyze_technicals_keys():
    t=analyze_technicals(fake_history())
    for k in ("price","rsi_14","sma_50","support_60d","resistance_60d"):
        assert t[k] is not None

def test_private_company():
    with pytest.raises(PrivateCompanyError):
        normalize_ticker("Figure AI")
    b=build_brief("Figure AI")
    assert b["private"] and "private company" in b["error"]

def test_brief_with_mocked_data(monkeypatch):
    monkeypatch.setattr(brief_mod,"fetch_history",lambda t: fake_history(t))
    monkeypatch.setattr(brief_mod,"fetch_news",lambda t: [
        {"title":"TEST announces phase 3 trial readout","link":"x","published":"",
         "catalysts":["phase 3","trial"]}])
    b=build_brief("TEST","long")
    assert 0<=b["signal_score"]<=100
    assert b["binary_catalyst_profile"] is True
    assert "not financial advice" in b["markdown"]
    assert b["scenarios"]["bull"] and b["risks"]

def test_provider_fallback_stooq_parse(monkeypatch):
    import signaldesk.providers as prov
    rows="Date,Open,High,Low,Close,Volume\n"+"\n".join(
        f"2025-01-{(i%28)+1:02d},10,11,9,{10+i*0.01},1000" for i in range(100))
    monkeypatch.setattr(prov,"_get",lambda url,timeout=20: rows.encode())
    h=_stooq("TEST","5y")
    assert len(h.close)==100 and h.source=="Stooq"
