# Defect Log

## Defect 1: All-Items Commodity Code Mismatch (`"0"` vs `"00"`)

- **What failed:** `build_monthly()` in `modules/integration.py` filtered `cpi_long` using `ALL_ITEMS_CODE = "0"`, while `modules/cleaning.py` standardized `commodity_code` as a two-digit string (`"00"` for All Items). As a result, filtering returned zero CPI rows and raised a misleading `ValueError: No region appears in both CPI and wage tables; check the crosswalk`.
- **How it was found:** Running the real cleaned CPI and wage tables through `build_monthly()` during integration testing.
- **Fix (PR #6):** Updated `ALL_ITEMS_CODE` in `modules/integration.py` to `"00"`, added an explicit error when no All-Items rows are found, and documented the two-digit string format in `docs/data_contract.md`.
- **Guard test:** Unit tests in `tests/test_integration.py` verifying that only `"00"` All-Items rows are selected and that missing All-Items rows raise a clear error.

---

## Defect 2: Region IV-B Wage Order Relabeling (`08 -> 09 -> 08`)

- **What failed:** A row in the NWPC wage PDF printed as `"under WO IV-B-08"` appeared after `WO IV-B-09`. The parser treated `"under WO IV-B-08"` as a new order ID, causing the region's order sequence to revert (`08`, `09`, `08`) and breaking downstream cycle segmentation.
- **How it was found:** Manual review of the cleaned `wage_orders` table against the source PDF.
- **Fix (PR #5):** Updated `modules/cleaning.py` to treat `"under WO"` references as explanatory notes rather than overriding the active wage order ID.
- **Guard test:** `test_no_order_id_reappears_after_another_order` in `tests/test_cleaning.py` ensures no region's wage order sequence reverts to an earlier order ID.