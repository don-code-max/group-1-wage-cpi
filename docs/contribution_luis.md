# Contribution statement: Luis Nikolai Cruzado

**Role:** visualization and Q3 forecast.

## Code I committed (PRs #4 and #13)
- `modules/forecast.py` (194 lines): no-change baseline, drift and ARIMA(0,1,1) forecasts, rolling-origin evaluation, a fit-statistics counter for non-converged ARIMA fits, and a 12-month real-wage projection.
- `tests/test_forecast.py` (12 tests), `run_forecast.py` (30 lines).
- `modules/visualization.py` (147 lines) and `tests/test_visualization.py` (5 tests): Q1 erosion bars (sorted so the largest loss is on top), Q2 growth bars and interval chart, Q3 forecast-vs-actual, Q3 projection chart.
- 2 lines in `main.py` that save the two new figures.
- Note: one early commit (`e506116`) shows the author name "Your Name" because Git's user name was not set on that computer.

## How I checked it
- 12 forecast tests and 5 visualization tests pass; the final commit has 80 tests in total.
- My robustness commit made all methods use the same forecast origins (an origin is dropped for all methods if any fails), counted ARIMA convergence warnings, and added input checks. During review, an AI-assisted mutation check caught 5 of 7 injected bugs.
- On the real data, the 12-month error (from `main.py`) is about 2.2% for ARIMA, 2.9% for drift and 3.8% for the no-change baseline; about 14% of ARIMA fits did not fully converge, and that is counted and reported.
- In the PR #13 description I stated the units (Q1 in %, Q2 in % per year, Q3 in 2018 pesos per day) and asked reviewers to check figure values against the CSVs. An independent re-run of `main.py` on the PR (AI-assisted, by Dek) reproduced the committed tables to within floating-point noise; the largest difference was 5.6e-5 pesos in the Q3 projection.

## Reviews
- I reviewed and approved Carlos's PR #5.
- Robert reviewed and approved my PR #4. GitHub shows no formal review on my PR #13.

## Outside or AI help
AI was used to verify and debug.
