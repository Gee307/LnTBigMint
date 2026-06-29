"""
Evaluation metrics and backtesting.

Gives an industry user the numbers needed to *trust* a forecast:

  * MAPE   - mean absolute percentage error (headline accuracy)
  * MAE    - mean absolute error (USD/t)
  * RMSE   - root mean squared error (penalises big misses)
  * Bias   - mean error (systematic over/under-prediction)
  * Directional accuracy - % of months we got the up/down move right
  * skill_vs_naive - MAE(model) / MAE(naive) over the SAME horizon, where
                     naive = the last known price held flat. <1 means the
                     model beats the obvious "assume no change" baseline.
  * Theil's U2 - RMSE(model) / RMSE(naive-flat). <1 is good.

The benchmark is the honest one a practitioner would use: at the cutoff,
just carry the last price forward unchanged for the whole horizon. Beating
that over 6-12 months is the bar a forecast has to clear to add value.

The backtest is an honest hold-out: train on everything up to a cutoff,
forecast the next `backtest_months`, compare to actuals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config
from . import forecast as fc


def accuracy(actual: np.ndarray, pred: np.ndarray, train_tail: np.ndarray) -> dict:
    actual = np.asarray(actual, dtype=float)
    pred = np.asarray(pred, dtype=float)
    err = pred - actual
    ape = np.abs(err) / np.abs(actual) * 100.0

    # Honest practitioner baseline: carry the last training price forward
    # flat across the whole horizon.
    naive_pred = np.full_like(actual, train_tail[-1])
    naive_mae = np.mean(np.abs(naive_pred - actual)) or 1e-9
    naive_rmse = np.sqrt(np.mean((naive_pred - actual) ** 2)) or 1e-9

    # Directional accuracy: compare sign of period-over-period change.
    prev = np.concatenate([[train_tail[-1]], actual[:-1]])
    dir_actual = np.sign(actual - prev)
    dir_pred = np.sign(pred - prev)
    dir_acc = np.mean(dir_actual == dir_pred) * 100.0

    model_mae = float(np.mean(np.abs(err)))
    model_rmse = float(np.sqrt(np.mean(err ** 2)))

    return {
        "MAPE_pct": round(float(np.mean(ape)), 2),
        "MAE_usd_t": round(model_mae, 2),
        "RMSE_usd_t": round(model_rmse, 2),
        "bias_usd_t": round(float(np.mean(err)), 2),
        "directional_acc_pct": round(float(dir_acc), 1),
        "skill_vs_naive": round(model_mae / naive_mae, 3),
        "theil_u2": round(model_rmse / naive_rmse, 3),
        "n_months": int(len(actual)),
    }


def backtest(price: pd.Series, drivers: pd.DataFrame | None = None,
             holdout: int | None = None, n_origins: int = 9) -> dict:
    """Rolling-origin backtest.

    Instead of judging the model on a single (hardest-possible) cutoff, we
    step the forecast origin back over `n_origins` recent months. At each
    origin we forecast `holdout` months and score every step against the
    realised price. Errors are pooled across origins, which gives a far more
    stable read on accuracy and lets us separate near-horizon (<=3m) skill -
    where a model should clearly beat a flat carry - from the long horizon.
    """
    holdout = holdout or config.FORECAST["backtest_months"]
    price = price.dropna()
    need = holdout + 24
    if len(price) <= need:
        return {"error": "insufficient history for backtest"}

    n_origins = max(1, min(n_origins, len(price) - need))
    full_act, full_pred, full_train_last = [], [], []
    near_act, near_pred, near_train_last = [], [], []

    for o in range(n_origins):
        end = len(price) - o                     # exclusive train end
        h = min(holdout, len(price) - end)        # steps with realised data
        if h < 1:
            continue
        train = price.iloc[:end]
        test = price.iloc[end:end + h]
        drv_train = None if drivers is None else drivers.loc[:train.index[-1]]
        pred = fc.forecast(train, drv_train, h=h)["forecast"].to_numpy()
        a, p = test.to_numpy(), pred[:len(test)]
        tl = train.to_numpy()[-1]
        full_act.append(a); full_pred.append(p); full_train_last.append(tl)
        k = min(3, len(a))                        # near horizon = first 3 steps
        near_act.append(a[:k]); near_pred.append(p[:k]); near_train_last.append(tl)

    def _agg(acts, preds, tls):
        A = np.concatenate(acts); P = np.concatenate(preds)
        T = np.concatenate([np.full(len(a), t) for a, t in zip(acts, tls)])
        err = P - A
        naive_mae = np.mean(np.abs(T - A)) or 1e-9
        naive_rmse = np.sqrt(np.mean((T - A) ** 2)) or 1e-9
        return {
            "MAPE_pct": round(float(np.mean(np.abs(err) / np.abs(A) * 100)), 2),
            "MAE_usd_t": round(float(np.mean(np.abs(err))), 2),
            "RMSE_usd_t": round(float(np.sqrt(np.mean(err ** 2))), 2),
            "bias_usd_t": round(float(np.mean(err)), 2),
            "skill_vs_naive": round(float(np.mean(np.abs(err)) / naive_mae), 3),
            "theil_u2": round(float(np.sqrt(np.mean(err ** 2)) / naive_rmse), 3),
        }

    out = _agg(full_act, full_pred, full_train_last)
    near = _agg(near_act, near_pred, near_train_last)
    # Directional accuracy on the 1-step-ahead call across origins.
    one_act = np.array([a[0] for a in full_act])
    one_pred = np.array([p[0] for p in full_pred])
    one_prev = np.array(full_train_last)
    out["directional_acc_pct"] = round(
        float(np.mean(np.sign(one_act - one_prev) == np.sign(one_pred - one_prev)) * 100), 1)
    out["near3m_MAPE_pct"] = near["MAPE_pct"]
    out["near3m_skill_vs_naive"] = near["skill_vs_naive"]
    out["n_origins"] = len(full_act)
    out["horizon"] = holdout
    return out
