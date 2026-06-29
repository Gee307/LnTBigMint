"""
BigMint-style price-assessment + forecast pipeline.

Mirrors the BigMint price-assessment mechanism (the attached methodology
flow chart) and extends it with a forward price-variation / forecast stage:

  Stage 1  MARKET STUDY        - scope: commodity, country, drivers.
  Stage 2  DATA COLLECTION     - gather monthly price + indicator panel.
  Stage 3  NORMALIZATION       - align units, currency, calendar.
  Stage 4  RATIONALIZATION     - outlier detection (robust z-score) and
                                 smoothing of obvious data errors.
  Stage 5  ASSESSMENT          - T1 (volume/median-anchored) and T2
                                 (most-tradable) prices -> assessed price,
                                 IEEMA sweet-spot price-variation index.
  Stage 6  FORECAST            - 6-12 month ensemble forecast + bands.
  Stage 7  PUBLICATION         - metrics, indicator dashboard, outlook.

The whole thing is driven from `assess()`, returning a structured dict per
country+commodity that the runner turns into CSVs, charts and a report.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config
from . import data_generator as dg
from . import indicators as ind_mod
from . import ieema_pvc as ieema
from . import forecast as fc
from . import metrics as me


# ---------------------------------------------------------------------------
# Stage 3-4 helpers
# ---------------------------------------------------------------------------
def _rationalize(price: pd.Series) -> tuple[pd.Series, list]:
    """Robust outlier handling (BigMint 'data rationalization').

    Flags points whose month-over-month return is a >4-MAD move and winsorises
    them to the local trend, returning the cleaned series + list of flags.
    """
    rets = price.pct_change()
    med = rets.median()
    mad = (rets - med).abs().median() or 1e-6
    robust_z = 0.6745 * (rets - med) / mad
    flags = price.index[robust_z.abs() > 4].tolist()
    clean = price.copy()
    for dt in flags:
        i = price.index.get_loc(dt)
        if 0 < i < len(price) - 1:
            clean.iloc[i] = 0.5 * (clean.iloc[i - 1] + price.iloc[i + 1])
    return clean, flags


def _t1_t2(price: pd.Series) -> dict:
    """BigMint-style transaction prices.

    T1 = volume-weighted-style anchor, approximated here by the 3-month
         median (robust central tendency of recent trades).
    T2 = most-tradable level, approximated by the latest spot blended with
         the 3-month mean (where the bulk of bids/offers cluster).
    Final assessed price = weighted blend (T1 60% / T2 40%), echoing the
    IEEMA-style weighting of a stable base and a current signal.
    """
    recent = price.tail(3)
    t1 = float(recent.median())
    t2 = float(0.5 * price.iloc[-1] + 0.5 * recent.mean())
    assessed = 0.6 * t1 + 0.4 * t2
    return {"T1": round(t1, 2), "T2": round(t2, 2), "assessed": round(assessed, 2)}


# ---------------------------------------------------------------------------
# Main per-cell assessment
# ---------------------------------------------------------------------------
def assess(country: str, commodity: str, data: dict, horizon: int | None = None) -> dict:
    horizon = horizon or config.FORECAST_MONTHS
    prices = data["prices"]
    panel = data["indicators"]
    ccy = config.COUNTRIES[country]["currency"]

    # Stage 2: collection
    price = dg.series_for(prices, country, commodity)

    # Stage 3-4: normalization already in USD/t; rationalization
    clean, flags = _rationalize(price)

    # Stage 5: assessment + IEEMA index
    tt = _t1_t2(clean)
    indicators = ind_mod.compute_indicators(clean, panel, commodity, ccy)
    ieema_index = ieema.build_index(commodity, country, clean, panel)
    # Driver frame for the regression member (reuse IEEMA driver assembly).
    drivers = ieema._driver_frame(commodity, country, clean, panel)

    # Stage 6: forecast + backtest accuracy
    fcast = fc.forecast(clean, drivers, h=horizon)
    bt = me.backtest(clean, drivers)

    # Local-currency forecast using the projected FX (last known FX held flat
    # for pegged; trend-continued for floating already inside driver, but for
    # the headline we apply the latest FX).
    fx_last = float(panel.set_index("date")[f"fx_{ccy}"].iloc[-1])
    fcast_local = (fcast["forecast"] * fx_last).round(2)

    # IEEMA forward variation: project the index via the same ensemble.
    ieema_fcast = fc.forecast(ieema_index, None, h=horizon)["forecast"]

    return {
        "country": country,
        "commodity": commodity,
        "currency": ccy,
        "history": clean,
        "outliers_flagged": [str(d.date()) for d in flags],
        "transaction_prices": tt,
        "indicators": indicators,
        "ieema_index": ieema_index,
        "ieema_forecast": ieema_fcast,
        "ieema_basket": ieema.sweet_spot(commodity).describe(),
        "forecast": fcast,
        "forecast_local": fcast_local,
        "fx_last": fx_last,
        "backtest": bt,
        "horizon": horizon,
        "summary": _summary(country, commodity, ccy, clean, tt, indicators,
                            fcast, fcast_local, ieema_index, ieema_fcast, bt),
    }


def _summary(country, commodity, ccy, price, tt, indicators, fcast, fcast_local,
             ieema_index, ieema_fcast, bt) -> dict:
    spot = float(price.iloc[-1])
    end = float(fcast["forecast"].iloc[-1])
    h6 = fcast["forecast"].iloc[min(5, len(fcast) - 1)]
    return {
        "spot_usd_t": round(spot, 2),
        "assessed_usd_t": tt["assessed"],
        "forecast_6m_usd_t": round(float(h6), 2),
        "forecast_12m_usd_t": round(end, 2),
        "forecast_12m_local": round(float(fcast_local.iloc[-1]), 2),
        "expected_change_12m_pct": round((end / spot - 1) * 100, 2),
        "ieema_index_now": round(float(ieema_index.iloc[-1]), 2),
        "ieema_index_12m": round(float(ieema_fcast.iloc[-1]), 2),
        "signal": indicators["composite_signal"],
        "backtest_mape_pct": bt.get("MAPE_pct"),
        "backtest_dir_acc_pct": bt.get("directional_acc_pct"),
    }


def run_all(horizon: int | None = None) -> dict:
    """Run the full grid: 2 commodities x 4 countries."""
    data = dg.build_dataset()
    results = {}
    for commodity in config.COMMODITIES:
        for country in config.COUNTRIES:
            results[(country, commodity)] = assess(country, commodity, data, horizon)
    return {"data": data, "results": results}
