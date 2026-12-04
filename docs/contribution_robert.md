# Contribution statement: Robert Gabriel Roldan

**Role:** NumPy analysis for Q1 and Q2.

## Code I committed (4 commits, PR #3)
- `modules/numpy_analysis.py` (364 lines): `compute_real_wage` (vectorised nominal / (CPI/100)), `compute_cycle_erosion`, `aggregate_cycles_by_order`, `bootstrap_erosion_ci`, `estimate_group_weights` (non-negative least squares), `compute_group_attribution`, `compute_growth_index`, `block_bootstrap_growth` and `permutation_test_regional_spread`.
- `tests/test_numpy_analysis.py` (24 tests, 256 lines).
- Commit messages: "Add vectorised real wage function and tests", "Add Q1 erosion, bootstrap CI, NNLS attribution, and Q2 permutation test", "Apply review fixes: tranche cycles, partial flags, validation, and 17 tests", "Add docstrings, aggregate_cycles_by_order, block_bootstrap_growth, and 7 tests".

## How I checked it
- 24 tests pass on the final commit.
- During review, Dek compared my functions with an independent reference implementation (AI-assisted) and the logic matched; a mutation check caught 10 of 12 deliberately injected bugs. The two not caught were a block-start off-by-one and `!= 0` vs `> 0`.
- Results on the real data (from `main.py`): average real-wage change per wage order ranges from about -3.4% (region VII) to about -6.5% (region V), with every region's 95% bootstrap interval below zero; no region's Q2 growth gap to the median excludes zero.

## Reviews
- I reviewed and approved Luis's PR #4 and Nico's PR #10.
- GitHub shows no formal review on my PR #3.

## Outside or AI help
AI was used to verify and debug.
