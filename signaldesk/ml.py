"""ML directional signal + honest walk-forward backtest.

Trains on a basket of liquid tickers; features are technical only.
Walk-forward: train on past, test on next chunk, roll forward.
Reports accuracy vs naive 'always up' baseline. This is a research
signal, not a prediction guarantee — markets are mostly noise at
these horizons and the backtest says so out loud.
"""
from __future__ import annotations
import base64, io, json, lzma, pickle
from pathlib import Path
from .providers import fetch_history
from .technicals import feature_row, FEATURE_NAMES

BASKET = ["NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL", "AMD", "TSLA",
          "VKTX", "MRNA", "PLTR", "SMCI", "COIN", "NFLX", "AVGO", "MU"]
ARTIFACT = Path(__file__).parent / "artifacts" / "model.pkl.xz.b64"
METRICS = Path(__file__).parent / "artifacts" / "backtest.json"
HORIZONS = {"short": 5, "long": 60}

def _dataset(tickers, horizon_days):
    X, y, dates = [], [], []
    for t in tickers:
        try: h = fetch_history(t, "5y")
        except Exception: continue
        for i in range(210, len(h.close) - horizon_days, 5):
            row = feature_row(h.close, h.volume, i)
            if row is None: continue
            X.append(row)
            y.append(1 if h.close[i+horizon_days] > h.close[i] else 0)
            dates.append(h.dates[i])
    order = sorted(range(len(dates)), key=lambda i: dates[i])
    return [X[i] for i in order], [y[i] for i in order], [dates[i] for i in order]

def _model(horizon="short"):
    # Chosen by walk-forward comparison (HGB vs RF vs logistic):
    # logistic wins short-horizon, random forest wins long-horizon.
    if horizon == "short":
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    from sklearn.ensemble import RandomForestClassifier
    return RandomForestClassifier(300, max_depth=6, random_state=42, n_jobs=-1)

def walk_forward_backtest(horizon="short", tickers=BASKET, folds=5):
    days = HORIZONS[horizon]
    X, y, dates = _dataset(tickers, days)
    n = len(X); fold = n // (folds + 1)
    correct = total = naive_correct = 0
    fold_results = []
    for f in range(folds):
        train_end = fold * (f + 1)
        test_end = min(n, train_end + fold)
        if test_end - train_end < 50: break
        m = _model(horizon); m.fit(X[:train_end], y[:train_end])
        preds = m.predict(X[train_end:test_end])
        actual = y[train_end:test_end]
        acc = sum(int(p == a) for p, a in zip(preds, actual)) / len(actual)
        naive = sum(actual) / len(actual)
        fold_results.append({"fold": f+1, "test_start": dates[train_end],
                             "n": len(actual), "accuracy": round(acc, 4),
                             "naive_always_up": round(naive, 4)})
        correct += sum(int(p == a) for p, a in zip(preds, actual))
        naive_correct += sum(actual); total += len(actual)
    return {"horizon": horizon, "horizon_days": days, "tickers": tickers,
            "samples": n, "folds": fold_results,
            "accuracy": round(correct/total, 4) if total else None,
            "naive_always_up": round(naive_correct/total, 4) if total else None}

def train_and_save():
    models, report = {}, {}
    for horizon in HORIZONS:
        report[horizon] = walk_forward_backtest(horizon)
        X, y, _ = _dataset(BASKET, HORIZONS[horizon])
        m = _model(horizon); m.fit(X, y)
        models[horizon] = m
    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    raw = lzma.compress(pickle.dumps({"models": models, "features": FEATURE_NAMES}), preset=6)
    ARTIFACT.write_bytes(base64.encodebytes(raw))
    METRICS.write_text(json.dumps(report, indent=2))
    return report

_cache = None
def load_models():
    global _cache
    if _cache is None:
        if not ARTIFACT.exists(): return None
        _cache = pickle.loads(lzma.decompress(base64.b64decode(ARTIFACT.read_bytes())))
    return _cache

def load_backtest():
    return json.loads(METRICS.read_text()) if METRICS.exists() else {}

def ml_signal(history, horizon="short"):
    bundle = load_models()
    if bundle is None:
        return {"available": False, "note": "Model not trained yet (run scripts/train.py)"}
    row = feature_row(history.close, history.volume, len(history.close)-1)
    if row is None:
        return {"available": False, "note": "Not enough history for ML features"}
    m = bundle["models"][horizon]
    proba = float(m.predict_proba([row])[0][1])
    bt = load_backtest().get(horizon, {})
    return {"available": True, "horizon": horizon,
            "horizon_days": HORIZONS[horizon],
            "prob_up": round(proba, 3),
            "direction": "up" if proba >= 0.5 else "down",
            "confidence": round(abs(proba-0.5)*2, 3),
            "backtest_accuracy": bt.get("accuracy"),
            "naive_baseline": bt.get("naive_always_up"),
            "note": "Technical-features model; backtest accuracy is the honest "
                    "expectation, not this single probability."}
