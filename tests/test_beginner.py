import math
import pytest
from fastapi.testclient import TestClient

from signaldesk.api import app
from signaldesk.beginner import (
    GLOSSARY, CHECKLIST, beginner_home, beginner_brief, dca_simulator,
    evaluate_checklist, money_calculator, risk_meter, verdict_plain,
    what_company_does, what_you_buy,
)
import signaldesk.brief as brief_mod
from signaldesk.brief import build_brief
from tests.test_signaldesk import fake_history

client = TestClient(app)


# ---------------------------------------------------------- calculator
def test_calculator_math():
    d = money_calculator(500, 125.0)
    assert d["shares"] == 4.0 and d["whole_shares"] == 4
    by_pct = {s["change_pct"]: s for s in d["scenarios"]}
    assert by_pct[-50]["value"] == 250.0 and by_pct[-50]["gain_loss"] == -250.0
    assert by_pct[-20]["value"] == 400.0
    assert by_pct[20]["value"] == 600.0
    assert by_pct[100]["value"] == 1000.0 and by_pct[100]["gain_loss"] == 500.0
    assert "5–10%" in d["guidance"]


def test_calculator_fractional_and_validation():
    d = money_calculator(50, 500.0)
    assert d["shares"] == pytest.approx(0.1) and d["whole_shares"] == 0
    with pytest.raises(ValueError):
        money_calculator(0, 100)
    with pytest.raises(ValueError):
        money_calculator(100, 0)
    with pytest.raises(ValueError):
        money_calculator(-5, 100)


def test_dca_math():
    d = dca_simulator(100, 10, 0)          # zero return = pure contributions
    assert d["total_contributed"] == 12000
    assert d["hypothetical_value"] == 12000
    assert d["hypothetical_growth"] == 0
    d = dca_simulator(100, 10, 7)
    assert d["total_contributed"] == 12000
    assert d["hypothetical_value"] > d["total_contributed"]
    # independent annuity-due check
    r, n = 0.07 / 12, 120
    expected = 100 * (((1 + r) ** n - 1) / r) * (1 + r)
    assert d["hypothetical_value"] == pytest.approx(expected, abs=0.01)
    assert "Hypothetical" in d["note"]
    with pytest.raises(ValueError):
        dca_simulator(0, 10, 7)


# ------------------------------------------------------------ risk meter
def test_risk_meter_bands_and_bad_month():
    assert risk_meter(15)["level"] == 1
    assert risk_meter(25)["level"] == 2
    assert risk_meter(45)["level"] == 3
    assert risk_meter(70)["level"] == 4
    assert risk_meter(90)["level"] == 5
    r = risk_meter(34.64)  # monthly sigma = 10 -> bad month ~16.5%
    assert r["bad_month_drop_pct"] == pytest.approx(16.5, abs=0.2)
    assert risk_meter(None)["level"] is None


def test_risk_meter_binary_is_coin_flip():
    r = risk_meter(30, binary=True)
    assert r["level"] == 5 and r["color"] == "red"
    assert "coin flip" in r["plain"].lower()


# ------------------------------------------------------- plain-English
def test_what_company_does_curated_and_fallbacks():
    assert "GPUs" in what_company_does("NVDA", {})
    assert "clinical trials" in what_company_does("VKTX", {})
    s = what_company_does("ZZZZ", {"name": "Zeta Corp", "sector": "Energy",
                                   "industry": "Oil & Gas"})
    assert "Oil & Gas" in s and "Energy" in s
    s = what_company_does("ZZZZ", {})
    assert "don't have a reliable description" in s  # never invents specifics


def test_what_you_buy():
    d = what_you_buy("NVDA", 150.0)
    assert d["coffees"] == 30 and "fraction" in d["plain"]
    d = what_you_buy("VOO", 500.0)
    assert d["is_etf"] and "bundle" in d["plain"]


def test_verdict_plain_no_jargon():
    for label in ("constructive", "cautious", "mixed"):
        text = verdict_plain(label, 50, "long")
        assert "RSI" not in text and "MACD" not in text
    assert "selling something" in verdict_plain("mixed", 50, "long")


def test_beginner_brief_fields(monkeypatch):
    monkeypatch.setattr(brief_mod, "fetch_history", lambda t: fake_history(t))
    monkeypatch.setattr(brief_mod, "fetch_news", lambda t: [
        {"title": "TEST phase 3 readout", "link": "x", "published": "",
         "catalysts": ["phase 3"]}])
    b = build_brief("TEST", "long")
    bg = b["beginner"]
    assert bg["available"] is True
    assert bg["what_company_does"] and bg["what_you_buy"]["plain"]
    assert bg["risk"]["level"] == 5  # binary catalyst
    assert 1 <= len(bg["what_could_go_wrong"]) <= 3
    assert "coin flip" in " ".join(bg["what_could_go_wrong"]).lower() or \
           "halves" in " ".join(bg["what_could_go_wrong"]).lower() or \
           "half" in " ".join(bg["what_could_go_wrong"]).lower()
    assert all(t in GLOSSARY for t in bg["glossary_terms"])


def test_beginner_brief_private():
    b = build_brief("Figure AI")
    assert b["beginner"]["available"] is False


# -------------------------------------------------------------- checklist
def test_checklist_all_good():
    answers = {c["id"]: c["good_answer"] for c in CHECKLIST}
    d = evaluate_checklist(answers)
    assert d["flags"] == [] and len(d["strengths"]) == len(CHECKLIST)


def test_checklist_flags_hype():
    answers = {c["id"]: c["good_answer"] for c in CHECKLIST}
    answers["hype"] = True       # buying because of hype = flag
    answers["understand"] = False
    d = evaluate_checklist(answers)
    assert {f["id"] for f in d["flags"]} == {"hype", "understand"}


def test_checklist_empty_and_partial():
    assert evaluate_checklist({})["answered"] == 0
    d = evaluate_checklist({"understand": True})
    assert d["answered"] == 1 and d["flags"] == []


# ------------------------------------------------------------------- API
def test_api_beginner_home():
    r = client.get("/api/beginner")
    assert r.status_code == 200
    d = r.json()
    for term in ("ticker", "share", "market cap", "earnings", "dividend",
                 "volatility", "ETF", "index fund"):
        assert term in d["glossary"]
    assert d["checklist"] and d["scam_red_flags"] and d["start_here"]
    assert "not financial advice" in d["disclaimer"]


def test_api_calculator_and_dca():
    r = client.post("/api/calculator", json={"amount": 500, "price": 125})
    assert r.status_code == 200 and r.json()["shares"] == 4.0
    assert client.post("/api/calculator",
                       json={"amount": -1, "price": 125}).status_code == 422
    r = client.post("/api/dca", json={"monthly": 100, "years": 10,
                                      "annual_return_pct": 7})
    assert r.status_code == 200
    assert r.json()["total_contributed"] == 12000


def test_api_checklist():
    r = client.post("/api/checklist", json={"answers": {"hype": True}})
    assert r.status_code == 200
    assert r.json()["flags"][0]["id"] == "hype"


def test_beginner_home_content_honesty():
    d = beginner_home()
    blob = str(d).lower()
    assert "guaranteed" in blob          # scam section names the tell
    assert "not recommendations" in blob or "not a recommendation" in blob
    assert "index fund" in blob
