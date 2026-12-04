# Data contract (shared tables)

cpi_long: region, commodity_code, commodity_group, year_month (YYYY-MM), cpi_index
commodity_code is a two-digit string; "00" = ALL ITEMS
wage_orders: region, wage_order, effective_date, total_low, total_high, date_inferred
monthly: region, year_month, cpi_all_items, wage_low, wage_high, real_wage_low, order_id

Region keys: NCR, CAR, I, II, III, IV-A, IV-B, V, VI, VII, VIII, IX, X, XI, XII, XIII, BARMM
Window: Jan 2018 to Aug 2026. Wage rule: lower bound of the range. NIR has no wage rows.
