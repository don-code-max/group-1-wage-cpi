# Contribution statement: Don Derek Magpantay (Dek)

**Role:** lead programmer: data acquisition, integration, `main.py`, README, notebook, final packaging.

## Code I committed
- `modules/acquisition.py` (103 lines): loaders for the PSA CPI file and the NWPC wage-order PDF, with required-field and type checks. PR #1.
- `modules/integration.py` (120 lines) and `tests/test_integration.py` (12 tests): expand wage orders to months, merge with CPI, and check keys, unmatched regions, row counts and duplicates. PR #2, then the "00" fix in PR #6.
- `build_dataset.py` (21 lines) and `outputs/monthly.csv` (1,768 rows). PR #7.
- `main.py` (178 lines): runs the whole pipeline, raw files to tables and figures, with `--skip-forecast`. PR #8.
- `README.md`, `requirements.txt`. PR #9.
- `notebooks/analysis.ipynb` and `.html`, executed. PRs #12 and #14.
- Raw data and inspection notebook, Oct 2, 2026.

## Outside or AI help
AI was used to verify and debug, and to help draft `main.py`, the README and the analysis notebook. I ran, read and tested those files myself.

## How I checked it
- 12 integration tests, plus the full test suite: 80 pass on the final commit.
- I ran the whole pipeline on the real cleaned tables, which found the `"0"` vs `"00"` defect (defect 1 in `docs/defect_log.md`) and led to PR #6.
- Integration checks printed by `build_monthly`: 1,976 CPI rows and 162 wage rows give 1,768 merged rows; NIR and PHILIPPINES are CPI-only; no duplicates; no missing wage rows.
- I re-ran the notebook from the project's own virtual environment on my Mac and checked that it has no errors.

## Reviews
- I reviewed Carlos's PR #11 (approved). GitHub also lists me as a reviewer on my own PR #2.
- Nico reviewed my PRs #1, #2, #12 (approved) and #14 (approved).
