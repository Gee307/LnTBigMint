"""
Central configuration for the BigMint-style Steel & Copper
Price Variation & Forecast Model (PVFM).

Everything that an industry professional may want to tune lives here:
geographies, commodities, the 10-year historical anchors used to
build a realistic dataset, the IEEMA "sweet-spot" price-variation
weight baskets, and the forecast settings.

All monetary anchors are calibrated to *real* historical behaviour
(LME copper, regional hot-rolled-coil steel, FX) so that the
synthetic monthly series tracks how these markets actually moved
between 2015 and mid-2025.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Scope
# ---------------------------------------------------------------------------
COMMODITIES = ["steel", "copper"]

# Country -> (currency code, USD->local FX anchors by year).
# UAE (AED) and Saudi (SAR) are USD-pegged; India/Japan float.
COUNTRIES = {
    "India":        {"currency": "INR", "unit": "per tonne"},
    "Japan":        {"currency": "JPY", "unit": "per tonne"},
    "UAE":          {"currency": "AED", "unit": "per tonne"},
    "Saudi Arabia": {"currency": "SAR", "unit": "per tonne"},
}

# Historical window for the model (monthly granularity).
HISTORY_START = "2015-01"
HISTORY_END   = "2025-06"

# Forecast horizon (months). 6-12 months requested -> default 12.
FORECAST_MONTHS = 12

# Reproducibility for the realistic synthetic generator.
RANDOM_SEED = 20240629

# ---------------------------------------------------------------------------
# FX anchors  (USD -> local), yearly averages calibrated to reality.
# Pegged currencies stay flat. Linear-interpolated month to month.
# ---------------------------------------------------------------------------
FX_ANCHORS = {
    "INR": {2015: 64.1, 2016: 67.2, 2017: 65.1, 2018: 68.4, 2019: 70.4,
            2020: 74.1, 2021: 73.9, 2022: 78.6, 2023: 82.6, 2024: 83.7, 2025: 85.6},
    "JPY": {2015: 121.0, 2016: 108.8, 2017: 112.2, 2018: 110.4, 2019: 109.0,
            2020: 106.8, 2021: 109.8, 2022: 131.5, 2023: 140.5, 2024: 151.4, 2025: 154.0},
    "AED": {y: 3.6725 for y in range(2015, 2026)},   # hard USD peg
    "SAR": {y: 3.7500 for y in range(2015, 2026)},   # hard USD peg
}

# ---------------------------------------------------------------------------
# Commodity benchmark anchors  (yearly AVERAGE price in USD / tonne).
# These reproduce the real shape of the market: the 2015-16 trough,
# the 2017-18 recovery, the 2020 COVID crash + rebound, the 2021-22
# super-spike, and the 2023-25 normalisation.
# ---------------------------------------------------------------------------

# LME copper cash settlement, USD/t (global benchmark, same base everywhere;
# country differences come from FX + a small regional premium below).
COPPER_USD_ANCHORS = {
    2015: 5495, 2016: 4868, 2017: 6170, 2018: 6530, 2019: 6000,
    2020: 6181, 2021: 9317, 2022: 8797, 2023: 8478, 2024: 9150, 2025: 9450,
}

# Hot-rolled-coil (HRC) steel, USD/t, by region. Steel is far more
# regional than copper, so each market carries its own anchor path.
STEEL_USD_ANCHORS = {
    "India":        {2015: 480, 2016: 470, 2017: 560, 2018: 600, 2019: 540,
                     2020: 520, 2021: 820, 2022: 760, 2023: 680, 2024: 640, 2025: 615},
    "Japan":        {2015: 470, 2016: 455, 2017: 580, 2018: 620, 2019: 560,
                     2020: 500, 2021: 870, 2022: 820, 2023: 740, 2024: 690, 2025: 660},
    "UAE":          {2015: 430, 2016: 410, 2017: 540, 2018: 590, 2019: 510,
                     2020: 470, 2021: 800, 2022: 730, 2023: 640, 2024: 600, 2025: 585},
    "Saudi Arabia": {2015: 440, 2016: 420, 2017: 545, 2018: 595, 2019: 515,
                     2020: 475, 2021: 810, 2022: 740, 2023: 650, 2024: 610, 2025: 590},
}

# Regional copper premium over LME cash (USD/t) - small, fairly stable.
COPPER_REGIONAL_PREMIUM = {
    "India": 120, "Japan": 95, "UAE": 110, "Saudi Arabia": 115,
}

# ---------------------------------------------------------------------------
# Exogenous market-indicator anchors (yearly averages).  Used to build the
# 10+ indicator panel that feeds both the forecast and the IEEMA basket.
# ---------------------------------------------------------------------------
INDICATOR_ANCHORS = {
    # Iron ore 62% Fe CFR China, USD/t  (steel raw material)
    "iron_ore": {2015: 56, 2016: 58, 2017: 71, 2018: 70, 2019: 93,
                 2020: 109, 2021: 160, 2022: 121, 2023: 119, 2024: 110, 2025: 100},
    # Premium hard coking coal FOB Australia, USD/t (steel raw material)
    "coking_coal": {2015: 89, 2016: 143, 2017: 187, 2018: 207, 2019: 178,
                    2020: 124, 2021: 224, 2022: 363, 2023: 296, 2024: 245, 2025: 195},
    # Brent crude, USD/bbl (energy proxy for both commodities)
    "energy": {2015: 52, 2016: 44, 2017: 54, 2018: 71, 2019: 64,
               2020: 42, 2021: 71, 2022: 99, 2023: 82, 2024: 80, 2025: 72},
    # Global manufacturing PMI (demand proxy, 50 = neutral)
    "pmi": {2015: 51.0, 2016: 51.5, 2017: 53.8, 2018: 52.6, 2019: 50.3,
            2020: 48.8, 2021: 54.3, 2022: 51.4, 2023: 49.2, 2024: 50.1, 2025: 50.6},
    # Baltic Dry Index (freight, demand-for-shipping proxy), index points
    "freight": {2015: 718, 2016: 676, 2017: 1145, 2018: 1349, 2019: 1344,
                2020: 1066, 2021: 2943, 2022: 1934, 2023: 1387, 2024: 1755, 2025: 1300},
    # US Dollar Index (DXY) - global risk/FX backdrop
    "dxy": {2015: 96, 2016: 96, 2017: 94, 2018: 95, 2019: 97,
            2020: 96, 2021: 92, 2022: 104, 2023: 103, 2024: 104, 2025: 101},
    # LME copper warehouse stocks, kt (inventory, inverse price pressure)
    "copper_stocks": {2015: 290, 2016: 320, 2017: 230, 2018: 160, 2019: 200,
                      2020: 130, 2021: 100, 2022: 90, 2023: 150, 2024: 280, 2025: 250},
}

# ---------------------------------------------------------------------------
# IEEMA "sweet-spot" price-variation baskets.
#
# IEEMA PVC form (from the attached circulars):
#     P = (P0 / 100) * ( FIXED + Σ wi * (Index_i / Index_0i) )
# where the weights (FIXED + all wi) sum to 100.
#
# Below are recommended *general* baskets - one steel-dominant, one
# copper-dominant - that an industry professional can use out of the box.
# Each maps to indicator series produced by the data layer.
# ---------------------------------------------------------------------------
IEEMA_SWEET_SPOT = {
    "steel": {
        "FIXED": 12,                # non-variable overhead / margin
        "components": {
            "steel":       45,      # HRC price itself
            "iron_ore":    12,      # iron ore (raw material)
            "coking_coal": 10,      # coking coal (raw material)
            "energy":       8,      # energy
            "labour":       8,      # CPI-IW labour
            "fx":           5,      # imported-input / FX exposure
        },
    },
    "copper": {
        "FIXED": 12,
        "components": {
            "copper":  58,          # LME copper itself
            "energy":   9,          # smelting / refining energy
            "labour":   7,          # labour
            "fx":      10,          # USD->local conversion (copper is USD-priced)
            "freight":  4,          # logistics / premium
        },
    },
}

# ---------------------------------------------------------------------------
# Forecast engine settings.
# ---------------------------------------------------------------------------
FORECAST = {
    # Ensemble member weights (auto-renormalised).
    "ensemble_weights": {
        "holt":        0.34,   # Holt linear trend (level + damped trend)
        "momentum":    0.20,   # short-term momentum / drift
        "meanrev":     0.18,   # mean reversion to long moving average
        "driver":      0.28,   # indicator-driven regression (anchored)
    },
    "holt_alpha": 0.50,        # level smoothing
    "holt_beta":  0.12,        # trend smoothing
    "holt_damping": 0.92,      # trend damping (<1 keeps long horizons sane)
    "meanrev_window": 18,      # months for the long anchor
    "meanrev_speed": 0.08,     # monthly pull toward anchor
    "momentum_window": 3,      # months for drift estimate
    "backtest_months": 12,     # hold-out window for accuracy metrics
    # Prediction-interval z-multipliers.
    "pi_levels": {"80%": 1.2816, "95%": 1.9600},
}
