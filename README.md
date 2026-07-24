# Steel & Copper — Price Variation & Forecast Model (PVFM)

## The problem this solves

Steel and copper prices swing 20–40% in a single year. If you buy, sell, or
sign long-term contracts tied to either metal, that volatility shows up as
real money in a few painful ways:

- **Escalation disputes.** Contracts with a price-variation clause (IEEMA or
  otherwise) settle on formulas nobody re-derives until there's a disagreement
  — and by then it's a negotiation, not a calculation.
- **Budgets built on guesswork.** Procurement and finance teams lock in
  forecasts 6–12 months out with no more rigor than "prices have been going
  up, so assume +X%."
- **No early warning.** By the time a price move is obvious in the headline
  number, the window to hedge, pre-buy, or renegotiate has usually closed.
- **Black-box tools.** The forecasting tools that do exist are either
  expensive terminal subscriptions or opaque models you can't audit line by
  line when a supplier or customer challenges a number.

This project exists so that anyone exposed to steel or copper price risk —
procurement, contracts, treasury, trading desks — can generate a **defensible,
reproducible forecast and escalation number in one command**, see exactly how
it was derived, and know how accurate it has actually been historically.

You don't need to care about IEEMA or BigMint methodology to use it: run the
model, get a 6–12 month price outlook with confidence bands, a plain-English
signal ("prices likely rising / range-bound / falling"), and — if you do have
an escalation clause to settle — the exact contract math behind it.

---

A **simple-but-good** price-variation and forecasting model for **steel** and
**copper** across **India, Japan, UAE and Saudi Arabia**, built on a
**BigMint-style price-assessment pipeline** and an **IEEMA price-variation
clause** (sweet-spot baskets). It produces a **6–12 month forecast** with
confidence bands, a full **market-indicator dashboard (15+ indicators)**, and
**backtested accuracy metrics** — everything an industry professional needs to
evaluate and act.

> Designed to be transparent: every number is reproducible and every model
> component is a few lines of readable arithmetic — no black boxes.

---

## 1. What it does

| Capability | Detail |
|---|---|
| **Coverage** | Steel (HRC) & Copper (LME-linked) · India, Japan, UAE, Saudi Arabia |
| **History** | 10+ years monthly (Jan-2015 → Jun-2025), USD/t **and** local currency |
| **Forecast** | 6–12 months ahead, ensemble + 80% / 95% prediction bands |
| **IEEMA PVC** | Sweet-spot price-variation index + concrete contract escalation |
| **Indicators** | 15+ price-derived and exogenous market indicators with a signal score |
| **Validation** | Hold-out backtest: MAPE, RMSE, skill-vs-naive, directional accuracy, Theil-U2 |
| **Outputs** | CSVs, PNG charts, and a human-readable `REPORT.md` |

---

## 2. Architecture — modelled on BigMint

The pipeline mirrors the BigMint price-assessment mechanism (the attached
methodology flow chart) and extends it with a forward forecast stage:

```
 Stage 1  MARKET STUDY      → scope: commodity, country, cost drivers
 Stage 2  DATA COLLECTION   → monthly prices + macro indicator panel
 Stage 3  NORMALIZATION     → common units (USD/t), currency, calendar
 Stage 4  RATIONALIZATION   → robust outlier detection (MAD z-score) + repair
 Stage 5  ASSESSMENT        → T1 (volume anchor) + T2 (most-tradable) → price
                              + IEEMA sweet-spot price-variation index
 Stage 6  FORECAST          → 6–12 month ensemble forecast + bands
 Stage 7  PUBLICATION       → metrics, dashboard, outlook report
```

`T1`/`T2`/assessed-price echo BigMint's transaction-price logic; the IEEMA
basket echoes the IEEMA escalation formula.

---

## 3. The IEEMA price-variation clause

From the attached IEEMA circulars (Rotating Machinery 2001, Power Electronics
2010, Cables 2010), the IEEMA PVC always takes the form:

```
P = (P0 / 100) · ( FIXED + Σ wi · (Index_i / Index_0i) )     with FIXED + Σ wi = 100
```

`P0` is the base contract price; each ratio measures how a cost driver moved
between the base date and settlement date.

### Sweet-spot baskets (general defaults used by this model)

**Steel** (steel-dominant):
```
P = (P0/100)·[ 12 + 45·steel + 12·iron_ore + 10·coking_coal + 8·energy + 8·labour + 5·fx ]
```
**Copper** (copper-dominant):
```
P = (P0/100)·[ 12 + 58·copper + 9·energy + 7·labour + 10·fx + 4·freight ]
```

These are tunable in `config.py → IEEMA_SWEET_SPOT`. Each basket is validated to
sum to 100.

**Worked example** (steel, India): a ₹50,000/t contract based Jan-2021 and
settled Jan-2022 escalates by **+19.2%** to **₹59,591/t**, with a full
per-driver contribution breakdown (steel +₹26.1k, coking coal +₹8.3k, iron ore
+₹6.6k, …).

---

## 4. The forecast engine (simple, explainable ensemble)

Four interpretable members, blended (weights in `config.py`):

1. **Holt** — damped linear trend (prevailing direction)
2. **Momentum** — decaying recent drift (short-term continuation)
3. **Mean-reversion** — pull toward an 18-month anchor (commodities revert)
4. **Driver regression** — ridge regression on exogenous drivers (cost-push /
   demand), with drivers projected forward by trend continuation

Prediction bands use historical 1-step residual volatility scaled by √horizon.

---

## 5. The 15+ market indicators

**Price-derived:** spot, MoM %, 3-month momentum %, YoY %, 3/6/12-month moving
averages, MA-crossover regime, annualised volatility, RSI (6M), distance from
12M MA, drawdown from 12M high.

**Exogenous:** raw-material cost index (iron ore + coking coal for steel; energy
for copper), Brent energy, manufacturing PMI, Baltic Dry freight, USD→local FX,
copper LME inventory level + trend, USD Index (DXY).

Each indicator gets a transparent −1 / 0 / +1 score; the votes combine into a
conservative **near-term market signal** (reported *alongside* the forecast, not
as a substitute for it).

---

## 6. Evaluation metrics (so you can trust it)

Honest **rolling-origin** backtest (step the forecast origin back over ~9
recent months, forecast, score every step against realised prices):

- **MAPE** — headline % accuracy
- **MAE / RMSE** — error in USD/t
- **skill-vs-naive** — MAE(model)/MAE(flat last-value) over the horizon (<1 = beats naive)
- **near-3m skill** — same, restricted to the 1–3 month horizon
- **Directional accuracy** — % of 1-step up/down calls right
- **Theil-U2** — vs flat-naive (<1 = good)
- **Bias** — systematic over/under-prediction

Typical results: copper MAPE ≈ 3.5%, directional accuracy ≈ 62%; steel MAPE ≈
2–7%. On *point* forecasts the model is competitive with (≈ on par with) a flat
last-value carry — which is a deliberately tough baseline for near-random-walk
prices — while adding what naive cannot: calibrated prediction intervals, a
directional signal, and the IEEMA cost-driver decomposition. We report these
numbers straight rather than overfitting the baseline.

---

## 7. Usage

```bash
pip install -r requirements.txt

python run_model.py                 # full grid, 12-month horizon
python run_model.py --horizon 6     # 6-month horizon
python run_model.py --no-charts     # skip PNG charts
```

### Outputs (`./outputs`)

| File | Contents |
|---|---|
| `REPORT.md` | Human-readable outlook + per-market detail |
| `summary.csv` | One-line outlook per country/commodity |
| `forecasts.csv` | Month-by-month forecast + 80/95% bands (USD & local) |
| `dashboard.csv` | Latest 15+ indicators per country/commodity |
| `ieema_index.csv` | IEEMA price-variation index (history + forecast) |
| `history.csv` | 10-yr monthly price history (USD & local) |
| `indicators.csv` | Full exogenous indicator panel |
| `charts/*.png` | Forecast fans + IEEMA index charts |

---

## 8. Project layout

```
config.py              # all tunables: scope, anchors, IEEMA baskets, forecast
run_model.py           # CLI entrypoint → CSVs, charts, REPORT.md
src/
  data_generator.py    # realistic 10-yr monthly data + indicator panel
  indicators.py        # 15+ market indicators + signal scoring
  ieema_pvc.py         # IEEMA PVC engine + sweet-spot baskets + index
  forecast.py          # ensemble forecast engine + prediction bands
  metrics.py           # backtest + accuracy metrics
  pipeline.py          # BigMint-style 7-stage orchestration
outputs/               # generated artifacts
```

---

## 9. A note on the data

The model ships with a **realistic synthetic dataset**: monthly series are
pinned to *real yearly-average anchors* (LME copper, regional HRC steel, FX,
iron ore, coking coal, Brent, PMI, freight) and shaped with the documented
shocks of the period — the 2015-16 trough, the 2017-18 recovery, the **Mar-2020
COVID crash and rebound**, the **2021 super-spike**, the **2022 war-driven
raw-material surge**, and the 2023-25 normalisation. The series therefore behave
the way these markets *actually moved*. To use live data, replace
`src/data_generator.build_dataset()` with a loader that returns the same
`{prices, indicators}` shape — every downstream stage is data-source agnostic.
