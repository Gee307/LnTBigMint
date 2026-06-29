#!/usr/bin/env python3
"""
Steel & Copper Price Variation & Forecast Model (PVFM)
======================================================
BigMint-style assessment + IEEMA price-variation + 6-12 month forecast for
steel and copper across India, Japan, UAE and Saudi Arabia.

Run:
    python run_model.py                 # full grid, 12-month horizon
    python run_model.py --horizon 6     # 6-month horizon
    python run_model.py --no-charts     # skip PNG charts

Outputs (in ./outputs):
    history.csv         10-yr monthly USD/t + local price history
    indicators.csv      exogenous market-indicator panel
    dashboard.csv       latest 10+ indicators per country/commodity
    forecasts.csv       month-by-month forecast + 80/95% bands (USD & local)
    ieema_index.csv     IEEMA sweet-spot price-variation index (history+fcast)
    summary.csv         one-line outlook per country/commodity
    REPORT.md           human-readable report
    charts/*.png        forecast + indicator charts
"""

from __future__ import annotations

import argparse
import os

import pandas as pd

import config
from src import pipeline


OUT = os.path.join(os.path.dirname(__file__), "outputs")


def _ensure_dirs():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(OUT, "charts"), exist_ok=True)


def _write_history(data):
    data["prices"].to_csv(os.path.join(OUT, "history.csv"), index=False)
    data["indicators"].to_csv(os.path.join(OUT, "indicators.csv"), index=False)


def _write_forecasts(results):
    rows, ieema_rows, dash_rows, sum_rows = [], [], [], []
    for (country, commodity), r in results.items():
        fc = r["forecast"]
        for dt, row in fc.iterrows():
            rows.append({
                "country": country, "commodity": commodity, "currency": r["currency"],
                "date": dt.date(),
                "forecast_usd_t": row["forecast"],
                "lo80_usd": row["lo80"], "hi80_usd": row["hi80"],
                "lo95_usd": row["lo95"], "hi95_usd": row["hi95"],
                "forecast_local": r["forecast_local"].loc[dt],
            })
        # IEEMA index: history + forecast
        for dt, v in r["ieema_index"].items():
            ieema_rows.append({"country": country, "commodity": commodity,
                               "date": dt.date(), "kind": "history", "ieema_index": round(v, 2)})
        for dt, v in r["ieema_forecast"].items():
            ieema_rows.append({"country": country, "commodity": commodity,
                               "date": dt.date(), "kind": "forecast", "ieema_index": round(v, 2)})
        # Dashboard of indicators
        d = {"country": country, "commodity": commodity}
        d.update({k: v for k, v in r["indicators"].items() if not k.startswith("_")})
        dash_rows.append(d)
        # Summary
        s = {"country": country, "commodity": commodity}
        s.update(r["summary"])
        sum_rows.append(s)

    pd.DataFrame(rows).to_csv(os.path.join(OUT, "forecasts.csv"), index=False)
    pd.DataFrame(ieema_rows).to_csv(os.path.join(OUT, "ieema_index.csv"), index=False)
    pd.DataFrame(dash_rows).to_csv(os.path.join(OUT, "dashboard.csv"), index=False)
    summary = pd.DataFrame(sum_rows)
    summary.to_csv(os.path.join(OUT, "summary.csv"), index=False)
    return summary


def _charts(results):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:                       # pragma: no cover
        print(f"[charts] skipped ({e})")
        return

    for commodity in config.COMMODITIES:
        fig, axes = plt.subplots(2, 2, figsize=(14, 9))
        fig.suptitle(f"{commodity.title()} - 10yr history + {config.FORECAST_MONTHS}m forecast (USD/t)",
                     fontsize=14, fontweight="bold")
        for ax, country in zip(axes.flat, config.COUNTRIES):
            r = results[(country, commodity)]
            hist = r["history"]
            fc = r["forecast"]
            ax.plot(hist.index, hist.values, color="#1f3b66", lw=1.3, label="history")
            ax.plot(fc.index, fc["forecast"], color="#d1492b", lw=1.8, label="forecast")
            ax.fill_between(fc.index, fc["lo95"], fc["hi95"], color="#d1492b", alpha=0.12)
            ax.fill_between(fc.index, fc["lo80"], fc["hi80"], color="#d1492b", alpha=0.22)
            s = r["summary"]
            ax.set_title(f"{country}  |  spot ${s['spot_usd_t']:,.0f}  "
                         f"-> 12m ${s['forecast_12m_usd_t']:,.0f} "
                         f"({s['expected_change_12m_pct']:+.1f}%)  [{s['signal']}]",
                         fontsize=9)
            ax.legend(fontsize=7, loc="upper left")
            ax.grid(alpha=0.25)
        fig.tight_layout(rect=[0, 0, 1, 0.96])
        path = os.path.join(OUT, "charts", f"{commodity}_forecast.png")
        fig.savefig(path, dpi=110)
        plt.close(fig)
        print(f"[charts] wrote {path}")

    # IEEMA index chart
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("IEEMA sweet-spot price-variation index (base=100) - India",
                 fontsize=13, fontweight="bold")
    for ax, commodity in zip(axes, config.COMMODITIES):
        r = results[("India", commodity)]
        ax.plot(r["ieema_index"].index, r["ieema_index"].values, color="#1f3b66", label="history")
        ax.plot(r["ieema_forecast"].index, r["ieema_forecast"].values,
                color="#d1492b", label="forecast")
        ax.axhline(100, color="grey", ls="--", lw=0.8)
        ax.set_title(commodity.title(), fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.25)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    path = os.path.join(OUT, "charts", "ieema_index.png")
    fig.savefig(path, dpi=110)
    plt.close(fig)
    print(f"[charts] wrote {path}")


def _report(summary: pd.DataFrame, results):
    lines = []
    add = lines.append
    add("# Steel & Copper Price Variation & Forecast Model — Report\n")
    add(f"_Horizon: {config.FORECAST_MONTHS} months · History: "
        f"{config.HISTORY_START} → {config.HISTORY_END} · "
        f"Markets: {', '.join(config.COUNTRIES)}_\n")
    add("Built on a BigMint-style assessment pipeline (market study → "
        "collection → normalization → rationalization → assessment → forecast "
        "→ publication) with an IEEMA sweet-spot price-variation clause.\n")

    add("## 1. Outlook summary (USD/t)\n")
    add("| Country | Commodity | Spot | Assessed | 6m | 12m | Δ12m | Near-term signal | Backtest MAPE | Dir.Acc |")
    add("|---|---|--:|--:|--:|--:|--:|---|--:|--:|")
    for _, r in summary.iterrows():
        add(f"| {r['country']} | {r['commodity']} | {r['spot_usd_t']:,.0f} | "
            f"{r['assessed_usd_t']:,.0f} | {r['forecast_6m_usd_t']:,.0f} | "
            f"{r['forecast_12m_usd_t']:,.0f} | {r['expected_change_12m_pct']:+.1f}% | "
            f"{r['signal']} | {r['backtest_mape_pct']}% | {r['backtest_dir_acc_pct']}% |")

    add("\n## 2. IEEMA sweet-spot price-variation baskets\n")
    for commodity in config.COMMODITIES:
        b = results[("India", commodity)]["ieema_basket"]
        add(f"**{commodity.title()}**: `{b}`\n")

    add("## 3. Per-market detail\n")
    for (country, commodity), r in results.items():
        s = r["summary"]
        ind = r["indicators"]
        add(f"### {country} — {commodity} ({r['currency']})")
        add(f"- Spot **${s['spot_usd_t']:,.0f}/t**, assessed **${s['assessed_usd_t']:,.0f}/t** "
            f"(T1 {r['transaction_prices']['T1']:,.0f} / T2 {r['transaction_prices']['T2']:,.0f})")
        add(f"- 6m forecast **${s['forecast_6m_usd_t']:,.0f}**, 12m **${s['forecast_12m_usd_t']:,.0f}** "
            f"(**{s['expected_change_12m_pct']:+.1f}%**); 12m local **{s['forecast_12m_local']:,.0f} {r['currency']}/t**")
        add(f"- Composite signal: **{s['signal']}**  ·  IEEMA index {s['ieema_index_now']:.1f} → {s['ieema_index_12m']:.1f}")
        add(f"- Key indicators: YoY {ind['yoy_pct']:+.1f}%, 3m mom {ind['momentum_3m_pct']:+.1f}%, "
            f"vol {ind['volatility_ann_pct']:.1f}%, RSI {ind['rsi_6m']}, PMI {ind['pmi']}, "
            f"trend {ind['ma_signal']}")
        if r["outliers_flagged"]:
            add(f"- Data rationalization flagged: {', '.join(r['outliers_flagged'])}")
        bt = r["backtest"]
        if "MAPE_pct" in bt:
            add(f"- Backtest (rolling, {bt['n_origins']} origins × {bt['horizon']}m): "
                f"MAPE {bt['MAPE_pct']}%, near-3m MAPE {bt['near3m_MAPE_pct']}%, "
                f"dir-acc {bt['directional_acc_pct']}%, "
                f"skill-vs-naive {bt['skill_vs_naive']} (near-3m {bt['near3m_skill_vs_naive']}), "
                f"Theil-U2 {bt['theil_u2']}")
        add("")

    add("## 4. How to read / use this model\n")
    add("- **Assessed price** is the BigMint-style fair value (T1 volume anchor "
        "blended with T2 most-tradable level).")
    add("- **Forecast bands**: inner = 80% confidence, outer = 95%.")
    add("- **IEEMA index** tracks cumulative price variation vs the base month "
        "using the sweet-spot cost basket — apply it to any base contract price "
        "to get the escalated price.")
    add("- **Signal** is a transparent vote across the indicator scores; treat "
        "it as a directional tilt, not a guarantee.")
    add("- **skill-vs-naive < 1** and **Theil-U2 < 1** mean the model beats a "
        "naive last-value (flat) forecast over the same horizon on the hold-out.\n")

    path = os.path.join(OUT, "REPORT.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print(f"[report] wrote {path}")


def main():
    ap = argparse.ArgumentParser(description="Steel & Copper PVFM")
    ap.add_argument("--horizon", type=int, default=config.FORECAST_MONTHS,
                    help="forecast horizon in months (default 12)")
    ap.add_argument("--no-charts", action="store_true", help="skip PNG charts")
    args = ap.parse_args()
    config.FORECAST_MONTHS = args.horizon

    _ensure_dirs()
    print(f"Running BigMint-style PVFM · horizon={args.horizon}m ...")
    bundle = pipeline.run_all(horizon=args.horizon)
    data, results = bundle["data"], bundle["results"]

    _write_history(data)
    summary = _write_forecasts(results)
    if not args.no_charts:
        _charts(results)
    _report(summary, results)

    print("\n=== OUTLOOK (USD/t) ===")
    cols = ["country", "commodity", "spot_usd_t", "forecast_6m_usd_t",
            "forecast_12m_usd_t", "expected_change_12m_pct", "signal",
            "backtest_mape_pct"]
    print(summary[cols].to_string(index=False))
    print(f"\nAll artifacts written to: {OUT}/")


if __name__ == "__main__":
    main()
