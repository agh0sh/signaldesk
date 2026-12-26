from __future__ import annotations
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from .brief import build_brief, DISCLAIMER
from .ml import load_backtest

app = FastAPI(title="SignalDesk", description="Stock research assistant (not financial advice)")
_STATIC = Path(__file__).parent / "static"

class BriefRequest(BaseModel):
    tickers: list[str]
    horizon: str = "long"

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
