from __future__ import annotations
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from .brief import build_brief, DISCLAIMER
from .ml import load_backtest
from .beginner import beginner_home, money_calculator, dca_simulator, evaluate_checklist

app = FastAPI(title="SignalDesk", description="Stock research assistant (not financial advice)")
_STATIC = Path(__file__).parent / "static"

class BriefRequest(BaseModel):
    tickers: list[str]
    horizon: str = "long"

class CalculatorRequest(BaseModel):
    amount: float
    price: float

class DcaRequest(BaseModel):
    monthly: float
    years: float
    annual_return_pct: float = 7.0

class ChecklistRequest(BaseModel):
    answers: dict[str, bool]

@app.get("/")
def index():
    return FileResponse(_STATIC / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "backtest_available": bool(load_backtest())}

@app.get("/api/backtest")
def backtest():
    return load_backtest()

@app.post("/api/brief")
def brief(req: BriefRequest):
    horizon = req.horizon if req.horizon in ("short", "long") else "long"
    return {"briefs": [build_brief(t, horizon) for t in req.tickers[:8]],
            "disclaimer": DISCLAIMER}

@app.get("/api/beginner")
def beginner():
    """Glossary, before-you-buy checklist, scam red flags, start-here path."""
    return {**beginner_home(), "disclaimer": DISCLAIMER}

@app.post("/api/calculator")
def calculator(req: CalculatorRequest):
    try:
        return money_calculator(req.amount, req.price)
    except ValueError as e:
        raise HTTPException(422, str(e))

@app.post("/api/dca")
def dca(req: DcaRequest):
    try:
        return dca_simulator(req.monthly, req.years, req.annual_return_pct)
    except ValueError as e:
        raise HTTPException(422, str(e))

@app.post("/api/checklist")
def checklist(req: ChecklistRequest):
    return evaluate_checklist(req.answers)
