# Collaboration records

Group 1 (COOL PALS), Programming for Data Science final project: real minimum wage vs regional CPI in the Philippines.

## 1. Responsibility matrix

| Member | Assigned responsibility | Main files (author per Git blame, final commit) |
|---|---|---|
| Daniel Nico Cruzado del Mundo (Nico, leader) | QA, tests, benchmark, defect log, collaboration records | `modules/benchmark.py` (118 lines), `tests/test_benchmark.py` (32), `tests/test_main_smoke.py` (13), `docs/defect_log.md` (17), `outputs/benchmark.csv` |
| Don Derek Magpantay (Dek, lead programmer) | Data acquisition, integration, `main.py`, README | `modules/acquisition.py` (103), `modules/integration.py` (120), `tests/test_integration.py` (94), `build_dataset.py` (21), `main.py` (178), `README.md` (104), `requirements.txt`, `notebooks/analysis.ipynb` and `.html` |
| Carlos Aaron (Martin) Lopez | Cleaning, region crosswalk, data documentation | `modules/cleaning.py` (192), `tests/test_cleaning.py` (155), `docs/data_documentation.md` (84) |
| Robert Gabriel Roldan | NumPy analysis (Q1 and Q2) | `modules/numpy_analysis.py` (364), `tests/test_numpy_analysis.py` (256) |
| Luis Nikolai Cruzado | Visualization and forecast (Q3) | `modules/forecast.py` (194), `tests/test_forecast.py` (128), `modules/visualization.py` (147), `tests/test_visualization.py` (58), `run_forecast.py` (30), 2 lines of `main.py` |

Line counts come from `git blame` on the final commit and measure authorship of the committed text only. They are not a measure of quality or effort.

Test counts on the final commit: 80 tests pass (cleaning 22, numpy_analysis 24, forecast 12, integration 12, visualization 5, benchmark 3, main smoke 2).

## 2. Reviews: plan and what GitHub shows

**Planned ring:** Dek reviews Carlos, Carlos reviews Luis, Luis reviews Robert, Robert reviews Nico, Nico reviews Dek.

**What GitHub shows** (Pull requests tab, search `is:pr reviewed-by:<username>`, checked on Dec 4, 2026 at about 22:06 to 22:08; the table in section 3 has the per-PR result):
- Nico reviewed Dek's PRs #1, #2, #12 (approved) and #14 (approved).
- Robert reviewed Luis's PR #4 (approved) and Nico's PR #10 (approved).
- Luis reviewed Carlos's PR #5 (approved).
- Dek reviewed Carlos's PR #11 (approved).
- **Carlos has no formal review on any PR.**
- **No formal review was found on PRs #3, #6, #7, #8, #9 and #13.** They may have plain comments, which this search does not list (search `is:pr commenter:<username>` or open each PR's Conversation tab). **[Members to confirm.]**

Where the plan and GitHub differ, GitHub is what happened. Do not describe the plan as fact.

## 3. Pull request log

All times are Dec 4, 2026 (Asia/Manila) unless noted. "Merged by" comes from the merge commit's author.

| PR | Branch | Author | What it added (from commits) | Merge time | Merged by | Formal review on GitHub |
|---|---|---|---|---|---|---|
| #1 | dek-acquisition | Dek | `modules/acquisition.py`: CPI and wage-PDF loaders with required-field and type checks | 10:54 | Dek | Nico (reviewed; no approval state shown) |
| #2 | dek-integration | Dek | `modules/integration.py` and tests: wage orders expanded to months and merged with CPI; follow-up commit "validate wage_orders columns and null effective dates (review feedback)" | 12:36 | Dek | Nico (reviewed; no approval state shown). Dek also appears as a reviewer on his own PR |
| #3 | robert-numpy-analysis | Robert (4 commits) | `modules/numpy_analysis.py` and tests: vectorised real wage, Q1 erosion, bootstrap CI, NNLS attribution, Q2 block bootstrap and permutation test; follow-up commit "Apply review fixes: tranche cycles, partial flags, validation, and 17 tests" | 13:47 | Carlos | No formal review found |
| #4 | luis-forecast | Luis (7 commits) | `modules/forecast.py`, `visualization.py`, `run_forecast.py`, tests; final commit "Forecast robustness: same origins, convergence count, input checks, tests" | 14:39 | Luis | Robert (approved) |
| #5 | carlos-clean-table | Carlos (2 commits) | `modules/cleaning.py` and tests; follow-up commit "Keep active order on under-WO tranches and add order-id/BARMM tests" (this fixed defect 2 in the defect log) | 14:41 | Carlos | Luis (approved) |
| #6 | dek-allitems-fix | Dek | Two-digit all-items code (`"00"`) and a clear error when missing (defect 1 in the defect log) | 14:53 | Dek | No formal review found |
| #7 | dek-dataset | Dek | `build_dataset.py` and `outputs/monthly.csv` (1,768 rows) | 15:07 | Dek | No formal review found |
| #8 | dek-main | Dek | `main.py` pipeline with Q1/Q2/Q3 result tables and figures | 15:23 | Dek | No formal review found |
| #9 | dek-readme | Dek | `README.md`; `requirements.txt` trimmed to the 7 real dependencies | 15:39 | Dek | No formal review found |
| #10 | nico-reliability-management | Nico | `modules/benchmark.py`, `tests/test_benchmark.py`, `tests/test_main_smoke.py`, `docs/defect_log.md`, `outputs/benchmark.csv` | 20:08 | Nico | Robert (approved) |
| #11 | carlos-docs | Carlos (3 commits) | `docs/data_documentation.md`; two follow-up commits: "Fix PDF access date" and "Remove unverified licence row; state BARMM latest row as a fact" | 21:00 | Carlos | Dek (approved) |
| #12 | dek-notebook | Dek | `notebooks/analysis.ipynb` and `.html` (executed), notebook tools pinned in `requirements.txt` | 21:32 | Dek | Nico (approved) |
| #13 | luis-figures | Luis | Q1 figure order fix, new Q2 interval figure and Q3 projection figure, tests (80 tests after this PR) | 21:39 | Luis | No formal review found |
| #14 | dek-notebook | Dek | Notebook and HTML re-executed with the final figures | 21:50 | Dek | Nico (approved) |

Earlier commits on Oct 2, 2026 (by Dek): initial project structure, raw CPI and wage-order files, raw PSA CPI file download (table 0012M4ACP22, downloaded 2 Oct 2026), and the first inspection notebook `inspection.ipynb`. The project skeleton and data contract were committed on Dec 3, 2026 (`db02ff6`).

One Luis commit (`e506116`, "Forecast baselines, ARIMA with input checks, rolling origin, tests") shows the author name "Your Name" because Git's user name was not configured on that computer. The email matches Luis's. **Luis to confirm.**

## 4. Review feedback and how it was answered

The commit history shows where review led to a change. Reviewer comments themselves are on GitHub and are not copied here. The source of the feedback in rows #2, #3 and #4 is not shown by the review search (for #2 Nico reviewed; for #4 Robert approved), 

| PR | Feedback or finding | Response (commit) | Verified how |
|---|---|---|---|
| #2 | Wage-order columns and null effective dates needed validation | Dek, `147637e` "validate wage_orders columns and null effective dates (review feedback)" | tests in `tests/test_integration.py` |
| #3 | Cycle logic and validation needed fixes; more tests | Robert, `4ab176d` "Apply review fixes: tranche cycles, partial flags, validation, and 17 tests", then `775d0ef` | 24 tests in `tests/test_numpy_analysis.py`; during review, Dek used an AI assistant to compare the code with a reference implementation and run a mutation check (10 of 12 injected bugs were caught; the two uncaught points were a block start off-by-one and `!= 0` vs `> 0`) |
| #4 | Forecast evaluation needed the same origins for all methods, a convergence count, and input checks | Luis, `6955d89` "Forecast robustness: same origins, convergence count, input checks, tests" | 12 tests; AI-assisted mutation check during review (5 of 7 caught) |
| #5 | Order id for region IV-B reverted (`08` -> `09` -> `08`) because "under WO" notes were read as new orders | Carlos, `a0574f7` "Keep active order on under-WO tranches and add order-id/BARMM tests" | `test_no_order_id_reappears_after_another_order` (defect 2) |
| #6 | End-to-end run on the real cleaned tables failed: integration looked for code `"0"`, cleaning writes `"00"` | Dek, `200d01d` | tests in `tests/test_integration.py`; full pipeline run (defect 1) |
| #7 | An AI review tool (Gemini) raised issues with the commit | Dek checked each point against the code before merging. | rerun of `build_dataset.py` |
| #10 | Benchmark times the project's own copies of the real-wage functions, not `numpy_analysis.compute_real_wage` | Kept as a stated limitation of the benchmark; the real-wage results of both versions were checked to be identical. | outputs compared |
| #11 | Licence row and BARMM line could not be verified from the source | Carlos, `fb14a37` "Remove unverified licence row; state BARMM latest row as a fact" | the cleaned table's latest BARMM row is WO 04 (Jul 17, 2025) |
| #13 | Q1 chart sorted with the smallest loss on top | Luis, `4cc1726`: `ascending=True`, plus a test that checks the bar order | 80 tests pass; figure inspected |

## 5. Group decisions

- Real wage = nominal wage / (CPI / 100), in 2018 pesos. Each region's CPI is 100 in its own 2018, so regions are compared by **growth**, not by price level.
- The integrated table covers 17 regions x 104 months (1,768 rows). NIR and PHILIPPINES have CPI only and no wage rows, so they are reported as unmatched, not dropped silently.
- Commodity code is a two-digit string; `"00"` is ALL ITEMS.
- Region mapping decisions (ARMM/BARMM joined, CMR to XII, CARAGA to XIII, MIMAROPA = IV-B) are documented in `docs/data_documentation.md`.
- The Q2 permutation test is supplementary and labelled that way.
- The Q3 projection is presented as a scenario ("if no new wage order is issued"), not as a prediction.
- Random seeds are fixed (42). ARIMA results can differ in the third decimal across machines, so reproduction is judged by comparing numbers, not image files.
- In the last figure round only Luis edited `main.py` and the output tables.

## 6. Paired work

None is recorded in Git.

## 7. Limits of this record

- It reflects the repository as of commit `f5e0b7d` (PR #14) plus any later records PR.
- Git authorship shows who committed text, not who thought of it or who used outside help. Each member's contribution statement says that in their own words, and the assistance disclosure covers external help.
- Review activity that exists only as GitHub comments is not copied here.
