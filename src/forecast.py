"""
Forecast engine.

Design goal (per the brief): *simple but good* - transparent enough that
an industry professional can explain every number, yet accurate enough to
be useful.  We use a small ensemble of four interpretable members:

  1. HOLT      - linear trend with damped slope (level + trend smoothing).
                 Captures the prevailing direction.
  2. MOMENTUM  - recent drift carried forward, decaying.
                 Captures short-term continuation.
  3. MEANREV   - pull toward a long (18M) moving-average anchor.
                 Captures the fact that commodities mean-revert.
  4. DRIVER    - regression on exogenous drivers (raw material, energy,
                 FX, PMI, freight), with the drivers themselves projected
                 by gentle trend continuation.
                 Captures cost-push / demand signals.

The members are blended with the weights in config.FORECAST.  Prediction
intervals come from the historical 1-step residual volatility scaled by
sqrt(horizon) - the standard, defensible approach.

No black boxes: every component is a few lines of arithmetic.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config


# ---------------------------------------------------------------------------
# Individual ensemble members.  Each returns a length-h numpy array.
# ---------------------------------------------------------------------------
def _holt(y: np.ndarray, h: int, alpha: float, beta: float, damp: float) -> np.ndarray:
    level = y[0]
    trend = y[1] - y[0] if len(y) > 1 else 0.0
    for t in range(1, len(y)):
        last_level = level
        level = alpha * y[t] + (1 - alpha) * (level + damp * trend)
        trend = beta * (level - last_level) + (1 - beta) * damp * trend
    out, d = [], damp
    for _ in range(h):
        out.append(level + d * trend)
        d = d * damp + 0  # damping compounds
        level = out[-1]
    return np.array(out)


def _momentum(y: np.ndarray, h: int, window: int) -> np.ndarray:
    if len(y) <= window:
        drift = 0.0
    else:
        drift = (y[-1] - y[-1 - window]) / window
    out, last = [], y[-1]
    for k in range(h):
        last = last + drift * (0.85 ** k)   # decaying drift
        out.append(last)
    return np.array(out)


def _meanrev(y: np.ndarray, h: int, window: int, speed: float) -> np.ndarray:
    anchor = np.mean(y[-window:]) if len(y) >= window else np.mean(y)
    out, last = [], y[-1]
    for _ in range(h):
        last = last + speed * (anchor - last)
        out.append(last)
    return np.array(out)


def _driver(y: np.ndarray, drivers: pd.DataFrame, h: int) -> np.ndarray:
    """Regress log-price on standardised drivers, project drivers forward by
    trend continuation, predict.  Falls back to last value if degenerate.
    """
    if drivers is None or drivers.shape[1] == 0 or len(y) < 24:
        return np.full(h, y[-1])
    X = drivers.to_numpy(dtype=float)
    # Standardise.
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Xs = (X - mu) / sd
    Xs = np.column_stack([np.ones(len(Xs)), Xs])
    ly = np.log(y)
    # Ridge for stability.
    lam = 1.0
    A = Xs.T @ Xs + lam * np.eye(Xs.shape[1])
    coef = np.linalg.solve(A, Xs.T @ ly)
    # Project each driver forward by its recent average slope.
    future = []
    for j in range(X.shape[1]):
        col = X[:, j]
        slope = (col[-1] - col[-7]) / 6 if len(col) > 7 else 0.0
        future.append([col[-1] + slope * (k + 1) for k in range(h)])
    Xf = np.array(future).T
    Xfs = (Xf - mu) / sd
    Xfs = np.column_stack([np.ones(h), Xfs])
    raw = np.exp(Xfs @ coef)
    # Bias-correct: anchor the path to the last observed price so the member
    # contributes the *driver-implied change*, not a fitted absolute level.
    fitted_last = float(np.exp(Xs[-1] @ coef))
    return raw * (y[-1] / fitted_last)


# ---------------------------------------------------------------------------
# Backtest residuals -> prediction-interval sigma.
# ---------------------------------------------------------------------------
def _residual_sigma(y: np.ndarray) -> float:
    """1-step naive-vs-actual residual std in *return* space."""
    rets = np.diff(np.log(y))
    if len(rets) < 6:
        return 0.04
    return float(np.std(rets[-24:] if len(rets) > 24 else rets, ddof=1))


def forecast(price: pd.Series, drivers: pd.DataFrame | None = None,
             h: int | None = None) -> pd.DataFrame:
    """Produce an h-month forecast with prediction bands.

    Returns a DataFrame indexed by future month with columns:
      forecast, lo80, hi80, lo95, hi95, and each member's path.
    """
    cfg = config.FORECAST
    h = h or config.FORECAST_MONTHS
    y = price.dropna().to_numpy(dtype=float)

    members = {
        "holt":     _holt(y, h, cfg["holt_alpha"], cfg["holt_beta"], cfg["holt_damping"]),
        "momentum": _momentum(y, h, cfg["momentum_window"]),
        "meanrev":  _meanrev(y, h, cfg["meanrev_window"], cfg["meanrev_speed"]),
        "driver":   _driver(y, drivers, h),
    }
    w = cfg["ensemble_weights"]
    wsum = sum(w.values())
    blend = sum(w[k] / wsum * members[k] for k in members)

    # Future dates.
    last_date = price.index[-1]
    fdates = pd.date_range(last_date, periods=h + 1, freq="MS")[1:]

    sigma = _residual_sigma(y)
    out = pd.DataFrame(index=fdates)
    out.index.name = "date"
    out["forecast"] = np.round(blend, 2)
    for lvl, z in cfg["pi_levels"].items():
        steps = np.arange(1, h + 1)
        band = blend * z * sigma * np.sqrt(steps)
        out[f"lo{lvl[:-1]}"] = np.round(blend - band, 2)
        out[f"hi{lvl[:-1]}"] = np.round(blend + band, 2)
    for k, v in members.items():
        out[f"m_{k}"] = np.round(v, 2)
    return out
