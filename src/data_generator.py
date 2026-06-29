"""
Realistic 10-year monthly data layer.

This module synthesises monthly price history for steel and copper across
India, Japan, UAE and Saudi Arabia, plus a panel of exogenous market
indicators.  The series are *not* random walks: they are pinned to real
yearly-average anchors (config.py) and shaped with the documented shocks
of the period, so the output behaves the way these markets actually did:

  * 2015-16 commodity trough
  * 2017-18 recovery
  * Mar-2020 COVID crash and the H2-2020 rebound
  * 2021 post-COVID super-spike (copper to ~10.7k, HRC to record highs)
  * 2022 war-driven coking-coal / energy surge
  * 2023-25 normalisation

Everything is deterministic given config.RANDOM_SEED so results are
reproducible for audit - exactly the discipline BigMint's methodology
calls for (verified, reproducible inputs).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config


def _month_index(start: str, end: str) -> pd.DatetimeIndex:
    return pd.period_range(start=start, end=end, freq="M").to_timestamp()


def _interp_yearly(anchors: dict, idx: pd.DatetimeIndex) -> np.ndarray:
    """Linear-interpolate yearly anchors (keyed by year) to monthly values.

    Anchors are treated as the value at mid-year (July) to avoid a
    step at every January.
    """
    # Convert to "days since epoch" on both sides so the interpolation is
    # immune to pandas/numpy datetime-resolution differences (ns vs us).
    epoch = pd.Timestamp("1970-01-01")
    day = pd.Timedelta(days=1)
    years = sorted(anchors)
    anchor_x = [(pd.Timestamp(f"{y}-07-01") - epoch) / day for y in years]
    anchor_y = [anchors[y] for y in years]
    xs = (idx - epoch) / day
    return np.interp(np.asarray(xs, dtype=float), anchor_x, anchor_y)


def _seasonal_factor(idx: pd.DatetimeIndex, amp: float, peak_month: int) -> np.ndarray:
    """Smooth annual seasonality, +/- `amp` fraction, peaking at peak_month."""
    m = idx.month.to_numpy()
    return 1.0 + amp * np.cos(2 * np.pi * (m - peak_month) / 12.0)


def _ar1_noise(n: int, rng: np.random.Generator, sigma: float, rho: float = 0.6) -> np.ndarray:
    """Auto-correlated multiplicative noise (markets are sticky, not IID)."""
    e = rng.normal(0.0, sigma, n)
    out = np.empty(n)
    out[0] = e[0]
    for t in range(1, n):
        out[t] = rho * out[t - 1] + e[t]
    return out


def _shock_overlay(idx: pd.DatetimeIndex) -> np.ndarray:
    """Multiplicative overlay for the well-known macro shocks of 2015-2025."""
    f = np.ones(len(idx))
    ym = idx.year * 100 + idx.month
    # COVID demand crash: Mar-May 2020 down, then sharp recovery into year-end.
    covid_dip = (ym >= 202003) & (ym <= 202005)
    f[covid_dip] *= 0.90
    rebound = (ym >= 202010) & (ym <= 202012)
    f[rebound] *= 1.05
    # 2021 super-spike crest (commodities broadly bid).
    spike = (ym >= 202104) & (ym <= 202106)
    f[spike] *= 1.07
    # 2022 war-driven energy/raw-material surge (H1).
    war = (ym >= 202203) & (ym <= 202206)
    f[war] *= 1.04
    return f


def build_dataset() -> dict:
    """Build the full data layer.

    Returns a dict with:
      'prices'      -> long DataFrame [date, country, commodity,
                       usd_per_t, local_per_t, currency]
      'indicators'  -> wide DataFrame indexed by date (exogenous panel)
    """
    rng = np.random.default_rng(config.RANDOM_SEED)
    idx = _month_index(config.HISTORY_START, config.HISTORY_END)
    n = len(idx)
    shock = _shock_overlay(idx)

    # ---- Exogenous indicator panel ---------------------------------------
    ind = pd.DataFrame(index=idx)
    ind.index.name = "date"
    seasonal_spec = {
        "iron_ore":   (0.05, 3), "coking_coal": (0.06, 11), "energy": (0.04, 1),
        "pmi":        (0.01, 4), "freight":     (0.10, 9),  "dxy":   (0.01, 6),
        "copper_stocks": (0.08, 2),
    }
    for name, anchors in config.INDICATOR_ANCHORS.items():
        base = _interp_yearly(anchors, idx)
        amp, peak = seasonal_spec.get(name, (0.03, 6))
        seas = _seasonal_factor(idx, amp, peak)
        noise = 1.0 + _ar1_noise(n, rng, sigma=0.025)
        sh = shock if name in ("iron_ore", "coking_coal", "energy", "freight") else 1.0
        series = base * seas * noise * sh
        if name == "pmi":
            series = base + _ar1_noise(n, rng, sigma=0.5)  # PMI is additive, not %.
        ind[name] = np.round(series, 2)

    # FX series (USD -> local) for each currency.
    for ccy, anchors in config.FX_ANCHORS.items():
        base = _interp_yearly(anchors, idx)
        if ccy in ("AED", "SAR"):
            ind[f"fx_{ccy}"] = np.round(base, 4)              # pegged, flat
        else:
            noise = 1.0 + _ar1_noise(n, rng, sigma=0.012)
            ind[f"fx_{ccy}"] = np.round(base * noise, 3)

    # Labour cost index (CPI-IW style), gently rising ~5%/yr, base 100 @2015.
    months_elapsed = np.arange(n)
    labour = 100.0 * (1.0 + 0.05 / 12) ** months_elapsed
    ind["labour"] = np.round(labour * (1.0 + _ar1_noise(n, rng, 0.004)), 2)

    # ---- Commodity price series ------------------------------------------
    rows = []
    # Copper: one global USD path, then per-country premium + FX.
    cu_usd_base = _interp_yearly(config.COPPER_USD_ANCHORS, idx)
    cu_seas = _seasonal_factor(idx, 0.025, 2)            # mild spring strength
    cu_noise = 1.0 + _ar1_noise(n, rng, sigma=0.035)
    cu_usd_global = cu_usd_base * cu_seas * cu_noise * shock

    for country, meta in config.COUNTRIES.items():
        ccy = meta["currency"]
        fx = ind[f"fx_{ccy}"].to_numpy()

        # Copper
        cu_usd = cu_usd_global + config.COPPER_REGIONAL_PREMIUM[country]
        for d, u, f in zip(idx, cu_usd, fx):
            rows.append((d, country, "copper", round(u, 2), round(u * f, 2), ccy))

        # Steel (regional anchors)
        st_base = _interp_yearly(config.STEEL_USD_ANCHORS[country], idx)
        st_seas = _seasonal_factor(idx, 0.03, 4)        # spring construction demand
        st_noise = 1.0 + _ar1_noise(n, rng, sigma=0.03)
        st_usd = st_base * st_seas * st_noise * shock
        for d, u, f in zip(idx, st_usd, fx):
            rows.append((d, country, "steel", round(u, 2), round(u * f, 2), ccy))

    prices = pd.DataFrame(
        rows, columns=["date", "country", "commodity", "usd_per_t", "local_per_t", "currency"]
    ).sort_values(["commodity", "country", "date"]).reset_index(drop=True)

    return {"prices": prices, "indicators": ind.reset_index()}


def series_for(prices: pd.DataFrame, country: str, commodity: str) -> pd.Series:
    """Convenience: USD/t time series for one country+commodity."""
    sub = prices[(prices.country == country) & (prices.commodity == commodity)]
    return pd.Series(sub.usd_per_t.to_numpy(), index=pd.DatetimeIndex(sub.date), name="usd_per_t")


if __name__ == "__main__":
    data = build_dataset()
    print("Prices rows:", len(data["prices"]))
    print(data["prices"].head())
    print("\nIndicators:", list(data["indicators"].columns))
    print(data["indicators"].tail(3).to_string())
