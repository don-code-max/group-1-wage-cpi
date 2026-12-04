# Peer reproduction record

Reproduced by Nico (not the author of the pipeline) on 4 Dec 2026, commit 2ecb668, on Windows 11 with Python 3.14.7. Fresh clone, new virtual environment, pip install -r requirements.txt, then python -m pytest tests -q (80 passed) and python main.py. The results matched the committed outputs; the numbers checked are below.

monthly rows: 1768
Q1 V: -0.065005405701991 VII: -0.0342128689644899 all ci_high<0: True
Q2 any differs: False
Q3 NCR: {'nominal_wage': 718.0, 'cpi_now': 131.6, 'forecast_cpi': 136.5086768878187, 'current_real_wage': 545.5927051671733, 'projected_real_wage': 525.9738914545662}
PNGs: ['forecast_vs_actual_NCR.png', 'q1_erosion_by_region.png', 'q2_growth_intervals.png', 'q2_real_wage_growth.png', 'q3_forecast_vs_actual_NCR.png', 'q3_projection.png']