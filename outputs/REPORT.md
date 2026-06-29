# Steel & Copper Price Variation & Forecast Model — Report

_Horizon: 12 months · History: 2015-01 → 2025-06 · Markets: India, Japan, UAE, Saudi Arabia_

Built on a BigMint-style assessment pipeline (market study → collection → normalization → rationalization → assessment → forecast → publication) with an IEEMA sweet-spot price-variation clause.

## 1. Outlook summary (USD/t)

| Country | Commodity | Spot | Assessed | 6m | 12m | Δ12m | Near-term signal | Backtest MAPE | Dir.Acc |
|---|---|--:|--:|--:|--:|--:|---|--:|--:|
| India | steel | 657 | 658 | 677 | 697 | +6.0% | neutral | 7.21% | 50.0% |
| Japan | steel | 635 | 655 | 618 | 608 | -4.3% | mild bearish | 6.38% | 37.5% |
| UAE | steel | 584 | 585 | 581 | 579 | -0.8% | mild bullish | 6.49% | 25.0% |
| Saudi Arabia | steel | 588 | 593 | 576 | 566 | -3.7% | neutral | 2.33% | 50.0% |
| India | copper | 9,599 | 9,579 | 9,451 | 9,376 | -2.3% | mild bullish | 3.55% | 62.5% |
| Japan | copper | 9,574 | 9,554 | 9,429 | 9,357 | -2.3% | mild bullish | 3.62% | 62.5% |
| UAE | copper | 9,589 | 9,569 | 9,444 | 9,371 | -2.3% | mild bullish | 3.6% | 62.5% |
| Saudi Arabia | copper | 9,594 | 9,574 | 9,449 | 9,376 | -2.3% | mild bullish | 3.59% | 62.5% |

## 2. IEEMA sweet-spot price-variation baskets

**Steel**: `P = (P₀/100) · [ 12 (fixed) + 45·steel/steel₀ + 12·iron_ore/iron_ore₀ + 10·coking_coal/coking_coal₀ + 8·energy/energy₀ + 8·labour/labour₀ + 5·fx/fx₀ ]`

**Copper**: `P = (P₀/100) · [ 12 (fixed) + 58·copper/copper₀ + 9·energy/energy₀ + 7·labour/labour₀ + 10·fx/fx₀ + 4·freight/freight₀ ]`

## 3. Per-market detail

### India — steel (INR)
- Spot **$657/t**, assessed **$658/t** (T1 657 / T2 660)
- 6m forecast **$677**, 12m **$697** (**+6.0%**); 12m local **58,450 INR/t**
- Composite signal: **neutral**  ·  IEEMA index 147.4 → 145.6
- Key indicators: YoY +3.4%, 3m mom -1.8%, vol 14.2%, RSI 70.1, PMI 51.2, trend bullish
- Backtest (rolling, 8 origins × 12m): MAPE 7.21%, near-3m MAPE 4.91%, dir-acc 50.0%, skill-vs-naive 1.201 (near-3m 1.083), Theil-U2 1.224

### Japan — steel (JPY)
- Spot **$635/t**, assessed **$655/t** (T1 659 / T2 650)
- 6m forecast **$618**, 12m **$608** (**-4.3%**); 12m local **91,534 JPY/t**
- Composite signal: **mild bearish**  ·  IEEMA index 143.4 → 138.7
- Key indicators: YoY -12.0%, 3m mom -11.7%, vol 12.2%, RSI 49.4, PMI 51.2, trend bearish
- Backtest (rolling, 8 origins × 12m): MAPE 6.38%, near-3m MAPE 6.27%, dir-acc 37.5%, skill-vs-naive 1.274 (near-3m 1.125), Theil-U2 1.256

### UAE — steel (AED)
- Spot **$584/t**, assessed **$585/t** (T1 584 / T2 586)
- 6m forecast **$581**, 12m **$579** (**-0.8%**); 12m local **2,128 AED/t**
- Composite signal: **mild bullish**  ·  IEEMA index 141.8 → 139.1
- Key indicators: YoY -4.0%, 3m mom -2.9%, vol 13.3%, RSI 48.8, PMI 51.2, trend bullish
- Backtest (rolling, 8 origins × 12m): MAPE 6.49%, near-3m MAPE 4.97%, dir-acc 25.0%, skill-vs-naive 1.454 (near-3m 1.306), Theil-U2 1.41

### Saudi Arabia — steel (SAR)
- Spot **$588/t**, assessed **$593/t** (T1 595 / T2 591)
- 6m forecast **$576**, 12m **$566** (**-3.7%**); 12m local **2,122 SAR/t**
- Composite signal: **neutral**  ·  IEEMA index 143.2 → 140.2
- Key indicators: YoY -8.5%, 3m mom -3.3%, vol 8.6%, RSI 0.0, PMI 51.2, trend bearish
- Data rationalization flagged: 2021-04-01
- Backtest (rolling, 8 origins × 12m): MAPE 2.33%, near-3m MAPE 1.67%, dir-acc 50.0%, skill-vs-naive 1.219 (near-3m 1.176), Theil-U2 1.242

### India — copper (INR)
- Spot **$9,599/t**, assessed **$9,579/t** (T1 9,599 / T2 9,550)
- 6m forecast **$9,451**, 12m **$9,376** (**-2.3%**); 12m local **786,607 INR/t**
- Composite signal: **mild bullish**  ·  IEEMA index 153.1 → 150.6
- Key indicators: YoY +13.7%, 3m mom -3.5%, vol 13.9%, RSI 50.5, PMI 51.2, trend bullish
- Data rationalization flagged: 2020-06-01
- Backtest (rolling, 8 origins × 12m): MAPE 3.55%, near-3m MAPE 3.25%, dir-acc 62.5%, skill-vs-naive 1.073 (near-3m 0.997), Theil-U2 1.058

### Japan — copper (JPY)
- Spot **$9,574/t**, assessed **$9,554/t** (T1 9,574 / T2 9,525)
- 6m forecast **$9,429**, 12m **$9,357** (**-2.3%**); 12m local **1,409,295 JPY/t**
- Composite signal: **mild bullish**  ·  IEEMA index 152.4 → 149.9
- Key indicators: YoY +13.7%, 3m mom -3.5%, vol 14.0%, RSI 50.5, PMI 51.2, trend bullish
- Data rationalization flagged: 2020-06-01
- Backtest (rolling, 8 origins × 12m): MAPE 3.62%, near-3m MAPE 3.28%, dir-acc 62.5%, skill-vs-naive 1.091 (near-3m 1.004), Theil-U2 1.075

### UAE — copper (AED)
- Spot **$9,589/t**, assessed **$9,569/t** (T1 9,589 / T2 9,540)
- 6m forecast **$9,444**, 12m **$9,371** (**-2.3%**); 12m local **34,417 AED/t**
- Composite signal: **mild bullish**  ·  IEEMA index 149.8 → 147.3
- Key indicators: YoY +13.7%, 3m mom -3.5%, vol 13.9%, RSI 50.5, PMI 51.2, trend bullish
- Data rationalization flagged: 2020-06-01
- Backtest (rolling, 8 origins × 12m): MAPE 3.6%, near-3m MAPE 3.27%, dir-acc 62.5%, skill-vs-naive 1.086 (near-3m 1.004), Theil-U2 1.07

### Saudi Arabia — copper (SAR)
- Spot **$9,594/t**, assessed **$9,574/t** (T1 9,594 / T2 9,545)
- 6m forecast **$9,449**, 12m **$9,376** (**-2.3%**); 12m local **35,162 SAR/t**
- Composite signal: **mild bullish**  ·  IEEMA index 149.8 → 147.3
- Key indicators: YoY +13.7%, 3m mom -3.5%, vol 13.9%, RSI 50.5, PMI 51.2, trend bullish
- Data rationalization flagged: 2020-06-01
- Backtest (rolling, 8 origins × 12m): MAPE 3.59%, near-3m MAPE 3.27%, dir-acc 62.5%, skill-vs-naive 1.086 (near-3m 1.004), Theil-U2 1.07

## 4. How to read / use this model

- **Assessed price** is the BigMint-style fair value (T1 volume anchor blended with T2 most-tradable level).
- **Forecast bands**: inner = 80% confidence, outer = 95%.
- **IEEMA index** tracks cumulative price variation vs the base month using the sweet-spot cost basket — apply it to any base contract price to get the escalated price.
- **Signal** is a transparent vote across the indicator scores; treat it as a directional tilt, not a guarantee.
- **skill-vs-naive < 1** and **Theil-U2 < 1** mean the model beats a naive last-value (flat) forecast over the same horizon on the hold-out.
