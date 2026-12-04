# Real Minimum Wage vs Regional Prices in the Philippines

Programming for Data Science, Group 1 (COOL PALS).

We ask whether the regional daily minimum wage has kept up with regional consumer prices since 2018, using official CPI data and the wage-order history.

## Questions

1. **Q1 Erosion per wage order.** How much real value does the minimum wage lose between wage orders, in each region, and which commodity groups drive the loss?
2. **Q2 Regional differences.** Do regions differ in real-wage growth since January 2018 by more than uncertainty and chance would explain?
3. **Q3 Forecast.** Can regional all-items CPI be forecast 12 months ahead better than a no-change guess, and where would the real wage land if no new wage order is issued?

Real wage = nominal daily minimum wage / (CPI / 100), in 2018 pesos. Each region's CPI is 100 in its own 2018, so **regional CPI levels are not comparable across regions; only growth is.**

## Data

| Source | File | Notes |
|---|---|---|
| PSA OpenSTAT, CPI by commodity group (2018 = 100) | `data/raw/psa_cpi_by_commodity_2018_2026.csv` | Jan 2018 to Aug 2026; Philippines plus 18 regions (including NIR); 14 items (all-items plus 13 groups) |
| NWPC, Summary of daily minimum wage rates per wage order, non-agriculture | `data/raw/Summary-of-DMWR-per-Wage-Order-by-Region_Non-Agriculture-1989-to-July-9_2026.pdf` | Edition of July 9, 2026 |

Table formats shared between modules are in `docs/data_contract.md`. Cleaning decisions are listed under "Assumptions and limits" below.

## How to run

Tested with Python 3.13 and 3.14.

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests -q          # 80 tests
python main.py                     # full pipeline, about 30 seconds
```

`python main.py --skip-forecast` reuses `outputs/forecast_results.csv` and takes about 5 seconds.

Results are reproducible: bootstrap steps use fixed seeds (42). The ARIMA fits can differ in the third decimal between computers (and the number of non-converged fits can differ by a few), so compare numbers rather than file bytes.

## What the pipeline produces (`outputs/`)

| File | Content |
|---|---|
| `monthly.csv` | Region-month table: CPI all-items, wage in force, real wage, order id (17 regions x 104 months) |
| `q1_order_erosion.csv` | Real-wage change per wage order per region (segments compounded) |
| `q1_summary.csv` | Average erosion per region with 95% bootstrap interval |
| `q1_group_attribution.csv` | Share of each commodity group in the CPI rise, per region |
| `q2_growth.csv` | Real-wage index (Jan 2018 = 100), annualised growth, block-bootstrap intervals |
| `forecast_results.csv` | Rolling-origin forecast error per region, method and horizon |
| `q3_projection.csv` | Real wage in 12 months if no new wage order is issued |
| `figures/` | Q1 erosion, Q2 growth and Q3 forecast figures |

## Repository layout

```
main.py              run everything
build_dataset.py     build outputs/monthly.csv only
run_forecast.py      run the Q3 forecast evaluation only
modules/
  acquisition.py     load the CPI CSV and the wage PDF text
  cleaning.py        clean CPI to long format; parse wage orders from the PDF
  integration.py     merge CPI and wage into the monthly table, with checks
  numpy_analysis.py  vectorised real wage, erosion, bootstrap, attribution (Q1, Q2)
  forecast.py        naive, drift and ARIMA forecasts, rolling-origin evaluation (Q3)
  visualization.py   figures
  benchmark.py       efficiency measure
tests/               pytest tests for every module
docs/                data contract
```

## Method in brief

- **Wage in force.** A wage order applies from the calendar month it takes effect; the starting wage is the last order before Jan 2018. The lower bound of the daily range is used.
- **Q1.** A cycle breaks on a new order or a change in the nominal wage (so tranches are not counted as erosion). Segments of one order are compounded. The first and last cycles are partial and left out of averages. Intervals come from a bootstrap over complete orders. Commodity group weights are estimated by non-negative least squares on the national series; they are estimates, not official PSA weights.
- **Q2.** Moving-block bootstrap (12-month blocks, same months for all regions) of annualised log real-wage growth, and each region's gap to the median region. A permutation test is reported only as a supplement.
- **Q3.** Rolling-origin evaluation (minimum 48 months of training) of no-change, 12-month drift and ARIMA(0,1,1) with drift on log CPI; error is the percent error of the CPI level. The projection holds the nominal wage constant and assumes no new wage order.

## Results (descriptive; see the report for discussion)

- **Q1.** In every region the average real-wage change per wage order is negative, from about -3.4% to -6.5%, and the 95% intervals exclude zero. Food, then housing and fuels, account for the largest shares of the CPI rise.
- **Q2.** Real wages are above their Jan 2018 level in all 17 regions (index about 103 to 137), but no region's gap to the median is distinguishable from zero with this method.
- **Q3.** Average 12-month error: ARIMA about 2.2%, drift about 2.9%, no-change about 3.8%. If no new order is issued, the projected real wage falls roughly 3.5% to 4.5% over the next 12 months.

## Assumptions and limits

- ARMM and BARMM are joined as `BARMM`. `CMR` is read as Region XII and `CARAGA` as Region XIII (inferred from the order of the PDF blocks). MIMAROPA is `IV-B`.
- NIR has CPI but no wage rows, so it is excluded from Q1 and Q2 and from the wage projection.
- One IV-B row in the PDF is labelled "under WO IV-B-08" but follows IV-B-09; it is treated as IV-B-09 (inference from its amount).
- Two wage dates are inferred from "months after effectivity" wording and flagged `date_inferred`.
- National commodity weights are applied to every region (assumption).
- About 14% of ARIMA fits did not converge (111 to 113 of 810 depending on the machine). The forecast window includes the 2022-23 inflation surge, so ARIMA's advantage may partly reflect that period. Rolling origins overlap, so the errors are not independent; we describe ARIMA as having a lower average error, not as significantly better.
- The wage in force for a month is the order effective in that calendar month, even if it started late in the month.

## Team

| Member | Role |
|---|---|
| Daniel Nico Cruzado del Mundo | Group leader; tests, benchmark, defect log |
| Don Derek Magpantay | Lead programmer; acquisition, integration, `main.py` |
| Carlos Aaron (Martin) Lopez | Cleaning and region crosswalk |
| Robert Gabriel Roldan | NumPy analysis (Q1, Q2) |
| Luis Nikolai Cruzado | Visualization and forecast (Q3) |

Work was done on one branch per member with pull requests and peer review (see the repository's pull request history).
## Repository and final commit

- Repository: https://github.com/don-code-max/group-1-wage-cpi
- Final commit: the commit tagged `final-submission`. The code, data and results are those of commit `f186120`; later commits only add documents (README, report, slides, records).
