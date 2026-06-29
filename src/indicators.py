"""
Market-indicator engine.

Computes a panel of 10+ indicators that industry professionals actually
watch, split into two groups:

  PRICE-DERIVED (from the commodity series itself)
    1.  Spot price (USD/t)            - the benchmark level
    2.  MoM % change                  - latest momentum
    3.  3-month momentum %            - short trend
    4.  YoY % change                  - cyclical position
    5.  3 / 6 / 12-month moving avgs  - trend backbone
    6.  MA crossover signal           - bull/bear regime (3M vs 12M)
    7.  Annualised volatility %       - risk
    8.  RSI (14-equivalent, 6M)       - overbought / oversold
    9.  Distance from 12M MA %        - stretch / mean-reversion pressure
   10.  Drawdown from 12M high %      - downside positioning

  EXOGENOUS (from the macro panel)
   11.  Raw-material cost index       - iron ore + coking coal (steel) /
                                        energy (copper)
   12.  Energy (Brent) level
   13.  Manufacturing PMI            - demand
   14.  Freight (Baltic Dry)         - logistics
   15.  FX (USD->local)              - currency translation
   16.  Inventory level + trend       - copper LME stocks
   17.  USD Index (DXY)              - macro backdrop

Each indicator also gets a simple, transparent bull/bear/neutral *score*
in {-1, 0, +1} so the model can build a composite signal an analyst can
read at a glance.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _pct(a, b):
    return np.nan if (b is None or b == 0 or pd.isna(b)) else (a / b - 1.0) * 100.0


def rsi(series: pd.Series, window: int = 6) -> float:
    """Wilder-style RSI on monthly data (default 6 months)."""
    delta = series.diff().dropna()
    if len(delta) < window:
        return np.nan
    gain = delta.clip(lower=0).rolling(window).mean().iloc[-1]
    loss = (-delta.clip(upper=0)).rolling(window).mean().iloc[-1]
    if loss == 0:
        return 100.0
    rs = gain / loss
    return float(100 - 100 / (1 + rs))


def annualised_vol(series: pd.Series, window: int = 12) -> float:
    rets = series.pct_change().dropna().tail(window)
    if len(rets) < 3:
        return np.nan
    return float(rets.std(ddof=1) * np.sqrt(12) * 100.0)


def compute_indicators(price: pd.Series, panel: pd.DataFrame,
                       commodity: str, currency: str) -> dict:
    """Build the full indicator dict for one country+commodity, as of the
    last observation in `price`.

    `panel` is the exogenous indicator DataFrame indexed by date.
    """
    price = price.dropna()
    p = price.iloc[-1]
    ma3 = price.rolling(3).mean().iloc[-1]
    ma6 = price.rolling(6).mean().iloc[-1]
    ma12 = price.rolling(12).mean().iloc[-1]
    high12 = price.tail(12).max()

    ind = {
        "spot_usd_t":        round(float(p), 2),
        "chg_mom_pct":       round(_pct(p, price.iloc[-2]), 2),
        "momentum_3m_pct":   round(_pct(p, price.iloc[-4]) if len(price) > 3 else np.nan, 2),
        "yoy_pct":           round(_pct(p, price.iloc[-13]) if len(price) > 12 else np.nan, 2),
        "ma_3m":             round(float(ma3), 2),
        "ma_6m":             round(float(ma6), 2),
        "ma_12m":            round(float(ma12), 2),
        "ma_signal":         "bullish" if ma3 > ma12 else "bearish",
        "volatility_ann_pct": round(annualised_vol(price), 2),
        "rsi_6m":            round(rsi(price), 1),
        "dist_from_ma12_pct": round(_pct(p, ma12), 2),
        "drawdown_from_high_pct": round(_pct(p, high12), 2),
    }

    # Exogenous, aligned to the last price date.
    last = panel.set_index("date").reindex(price.index).iloc[-1]
    if commodity == "steel":
        rawmat = 0.6 * last["iron_ore"] + 0.4 * last["coking_coal"]
        ind["raw_material_index"] = round(float(rawmat), 2)
    else:
        ind["raw_material_index"] = round(float(last["energy"]), 2)
    ind["energy_brent"] = round(float(last["energy"]), 2)
    ind["pmi"] = round(float(last["pmi"]), 1)
    ind["freight_bdi"] = round(float(last["freight"]), 0)
    ind["dxy"] = round(float(last["dxy"]), 1)
    ind["fx_usd_local"] = round(float(last[f"fx_{currency}"]), 4)
    if commodity == "copper":
        stocks = panel.set_index("date")["copper_stocks"].reindex(price.index)
        ind["inventory_kt"] = round(float(stocks.iloc[-1]), 1)
        ind["inventory_trend_pct"] = round(_pct(stocks.iloc[-1], stocks.iloc[-4]), 2)

    ind["_scores"] = _score(ind, commodity)
    ind["composite_signal"] = _composite(ind["_scores"])
    return ind


def _score(ind: dict, commodity: str) -> dict:
    """Translate raw indicators into a transparent -1/0/+1 bull-bear score."""
    s = {}

    def band(x, lo, hi):
        if pd.isna(x):
            return 0
        return 1 if x > hi else (-1 if x < lo else 0)

    s["momentum"]   = band(ind["momentum_3m_pct"], -3, 3)
    s["yoy"]        = band(ind["yoy_pct"], -5, 5)
    s["trend"]      = 1 if ind["ma_signal"] == "bullish" else -1
    s["stretch"]    = -band(ind["dist_from_ma12_pct"], -8, 8)   # over-stretched = mean-revert
    # RSI: >70 overbought (bearish), <30 oversold (bullish).
    rsi_v = ind["rsi_6m"]
    s["rsi"]        = 0 if pd.isna(rsi_v) else (-1 if rsi_v > 70 else (1 if rsi_v < 30 else 0))
    s["pmi"]        = band(ind["pmi"], 49.0, 51.0)
    s["freight"]    = band(ind["freight_bdi"], 1000, 1800)
    s["dxy"]        = -band(ind["dxy"], 99, 104)                 # strong USD = commodity headwind
    if commodity == "copper" and "inventory_trend_pct" in ind:
        s["inventory"] = -band(ind["inventory_trend_pct"], -5, 5)  # rising stocks = bearish
    return s


def _composite(scores: dict) -> str:
    """Near-term market-positioning tilt from the indicator vote.

    Thresholds are deliberately conservative: on a ~9-indicator vote it
    takes a broad consensus (>=5) to read 'strong', so the signal does not
    overstate a marginal lean.  This is a near-term momentum/positioning
    read and is reported alongside (not in place of) the model forecast.
    """
    total = sum(scores.values())
    if total >= 5:
        return "strong bullish"
    if total >= 2:
        return "mild bullish"
    if total <= -5:
        return "strong bearish"
    if total <= -2:
        return "mild bearish"
    return "neutral"
