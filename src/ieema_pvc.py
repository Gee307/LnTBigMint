"""
IEEMA Price Variation Clause (PVC) engine.

Implements the IEEMA price-variation formula exactly as defined in the
attached IEEMA circulars (Rotating Machinery 2001, Power Electronics 2010,
Cables 2010).  The general form is:

    P = (P0 / 100) * ( FIXED + Σ wi * (Index_i / Index_0i) )

where FIXED + Σ wi = 100.  P0 is the base (quoted) price and the index
ratios capture how each cost driver moved between the base date and the
"as-on" date.

This module:
  * validates that a basket's weights sum to 100,
  * evaluates the clause for any base/current date pair,
  * builds a monthly IEEMA composite *index* (a price-variation curve)
    from the data layer, and
  * exposes the two general "sweet-spot" baskets (steel / copper) defined
    in config.py so a professional can apply them out of the box.

The IEEMA index is also a forecastable quantity: project the drivers
forward and the clause yields a forward price-variation factor.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config


class IEEMABasket:
    """A single IEEMA price-variation basket (e.g. the steel sweet-spot)."""

    def __init__(self, name: str, fixed: float, components: dict):
        self.name = name
        self.fixed = float(fixed)
        self.components = dict(components)
        total = self.fixed + sum(self.components.values())
        if abs(total - 100.0) > 1e-6:
            raise ValueError(
                f"IEEMA basket '{name}' weights must sum to 100, got {total}"
            )

    def factor(self, base_row: pd.Series, cur_row: pd.Series) -> float:
        """Price-variation factor P/P0 given base and current driver rows.

        Each component name must be a column in the driver rows.
        """
        acc = self.fixed
        for comp, w in self.components.items():
            b = base_row[comp]
            c = cur_row[comp]
            if b == 0 or pd.isna(b) or pd.isna(c):
                # Missing driver -> treat as no variation (ratio 1).
                acc += w
            else:
                acc += w * (c / b)
        return acc / 100.0

    def apply(self, p0: float, base_row: pd.Series, cur_row: pd.Series) -> float:
        return p0 * self.factor(base_row, cur_row)

    def describe(self) -> str:
        parts = [f"{self.fixed:.0f} (fixed)"]
        parts += [f"{w:.0f}·{c}/{c}₀" for c, w in self.components.items()]
        return f"P = (P₀/100) · [ " + " + ".join(parts) + " ]"


def sweet_spot(commodity: str) -> IEEMABasket:
    spec = config.IEEMA_SWEET_SPOT[commodity]
    return IEEMABasket(f"{commodity}-sweet-spot", spec["FIXED"], spec["components"])


def _driver_frame(commodity: str, country: str, price: pd.Series,
                  panel: pd.DataFrame) -> pd.DataFrame:
    """Assemble the driver matrix (one column per basket component) aligned
    to the price index.
    """
    ccy = config.COUNTRIES[country]["currency"]
    pan = panel.set_index("date").reindex(price.index)
    df = pd.DataFrame(index=price.index)
    if commodity == "steel":
        df["steel"] = price.values
        df["iron_ore"] = pan["iron_ore"].values
        df["coking_coal"] = pan["coking_coal"].values
        df["energy"] = pan["energy"].values
        df["labour"] = pan["labour"].values
        df["fx"] = pan[f"fx_{ccy}"].values
    else:  # copper
        df["copper"] = price.values
        df["energy"] = pan["energy"].values
        df["labour"] = pan["labour"].values
        df["fx"] = pan[f"fx_{ccy}"].values
        df["freight"] = pan["freight"].values
    return df


def build_index(commodity: str, country: str, price: pd.Series,
                panel: pd.DataFrame, base_date=None) -> pd.Series:
    """Monthly IEEMA price-variation index (base date = 100).

    This is the headline curve a contract manager would track: it shows
    the cumulative IEEMA-formula price variation versus the chosen base
    month, blending the commodity with its cost drivers.
    """
    basket = sweet_spot(commodity)
    drivers = _driver_frame(commodity, country, price, panel)
    if base_date is None:
        base_row = drivers.iloc[0]
    else:
        base_row = drivers.loc[base_date]
    idx_vals = [basket.factor(base_row, drivers.iloc[i]) * 100.0
                for i in range(len(drivers))]
    return pd.Series(idx_vals, index=price.index, name=f"ieema_{commodity}_index")


def evaluate(commodity: str, country: str, price: pd.Series, panel: pd.DataFrame,
             p0: float, base_date, cur_date) -> dict:
    """Evaluate the sweet-spot clause for a concrete contract:
    base price p0 set on base_date, settled on cur_date.
    """
    basket = sweet_spot(commodity)
    drivers = _driver_frame(commodity, country, price, panel)
    base_row = drivers.loc[base_date]
    cur_row = drivers.loc[cur_date]
    factor = basket.factor(base_row, cur_row)
    # Per-component contribution breakdown (how each driver moved the price).
    breakdown = {"FIXED": basket.fixed / 100.0 * p0}
    for comp, w in basket.components.items():
        ratio = 1.0 if base_row[comp] == 0 else cur_row[comp] / base_row[comp]
        breakdown[comp] = w / 100.0 * ratio * p0
    return {
        "basket": basket.name,
        "formula": basket.describe(),
        "p0": p0,
        "factor": round(factor, 4),
        "p_adjusted": round(p0 * factor, 2),
        "variation_pct": round((factor - 1) * 100, 2),
        "contribution": {k: round(v, 2) for k, v in breakdown.items()},
    }
