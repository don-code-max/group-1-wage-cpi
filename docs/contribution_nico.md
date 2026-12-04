# Contribution statement: Daniel Nico Cruzado del Mundo (Nico)

**Role:** group leader; QA, tests, benchmark, defect log, collaboration records.

## Code I committed
- `modules/benchmark.py` (118 lines): times a vectorised NumPy real-wage computation against a plain Python loop, on the real shape (17 regions x 104 months) and on a larger synthetic array (1000 x 1000); writes `outputs/benchmark.csv`. Run with `python -m modules.benchmark`. PR #10.
- `tests/test_benchmark.py` (3 tests: loop and vectorised results agree, invalid inputs raise `ValueError`, and `run_benchmark` returns a row with matching outputs) and `tests/test_main_smoke.py` (2 tests: `find_wage_pdf` raises a clear `FileNotFoundError` when no wage PDF is present, and finds one when it is). PR #10.
- `docs/defect_log.md` (2 defects) and `outputs/benchmark.csv`. PR #10.
- Collaboration records, peer reproduction record and my contribution statement.

## How I checked it
- 77 tests passed on my branch before the later PRs; the final commit has 80.
- The benchmark checks that both versions give the same values (`outputs_match = True`) before reporting a speedup.
- My results on Windows 11 (Python 3.14.7): about 31.9 times faster on the real shape (0.643 ms loop vs 0.020 ms vectorised, median of 7 runs) and about 55.0 times on the 1,000,000-cell array (692.5 ms vs 12.6 ms).
- Limitation: the benchmark times its own copies of the formula, not `numpy_analysis.compute_real_wage`; the results of the two versions were checked to be identical.

## Reviews
- I reviewed Dek's PRs #1, #2, #12 (approved) and #14 (approved).
- Robert reviewed and approved my PR #10.

## One bug I documented and how it was verified
Defect log entries: (1) the `"0"` vs `"00"` all-items code mismatch, fixed in PR #6 and guarded by a test; (2) the IV-B order-id relabel (`08` -> `09` -> `08`), fixed in PR #5 and guarded by `test_no_order_id_reappears_after_another_order`.

## Outside or AI help
AI was used to verify and debug.
