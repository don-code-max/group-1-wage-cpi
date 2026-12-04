# Contribution statement: Carlos Aaron (Martin) Lopez

**Role:** cleaning, region crosswalk, data documentation.

## Code and documents I committed
- `modules/cleaning.py` (192 lines): cleans the PSA CPI table (placeholder values, wide to long, two-digit commodity codes) and the NWPC wage-order PDF text (order ids, effective dates, wage ranges). It reports before-and-after quality counts. PR #5.
- `tests/test_cleaning.py` (22 tests). PR #5.
- `docs/data_documentation.md` (84 lines): sources, access dates, raw-file facts, cleaned tables, cleaning rules, region mapping decisions (ARMM/BARMM, CMR to XII, CARAGA to XIII, MIMAROPA = IV-B), limits and checks. PR #11.

## How I checked it
- Before-and-after counts reported by the cleaning functions: the CPI table goes from 266 rows with 1,330 missing placeholder values to 27,664 long rows with 0 missing; the wage report counts 559 records, 558 parsed, 1 unparsed (kept out, not guessed), 2 dates inferred (flagged), and 162 rows kept.
- My follow-up commit in PR #5 fixed an order-id bug found in review: a row printed "under WO IV-B-08" was read as a new order, so IV-B's order ids went `08`, `09`, `08`. The guard is `test_no_order_id_reappears_after_another_order`.
- After PR #11 review I removed an unverified licence row and rewrote the BARMM line to say only what the data shows (the latest BARMM row is WO 04, Jul 17, 2025).
- I compared the region labels with the PDF pages (the CMR and CARAGA labels are printed in the PDF).

## Reviews
- Luis reviewed and approved my PR #5; Dek reviewed and approved my PR #11.
- I merged Robert's PR #3 (13:47) and my own PRs #5 and #11.

## Outside or AI help
AI was used to verify and debug.
