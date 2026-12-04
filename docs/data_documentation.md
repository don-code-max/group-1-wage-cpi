# Data documentation

Group 1 (COOL PALS). Real minimum wage vs regional CPI, Philippines. Author: Carlos Aaron Lopez.

## 1. Sources

| | CPI | Minimum wage |
|---|---|---|
| Provider | Philippine Statistics Authority (PSA), OpenSTAT | National Wages and Productivity Commission (NWPC), DOLE |
| Table | 0012M4ACP22, CPI by commodity group (2018 = 100) | Summary of Daily Minimum Wage Rates per Wage Order by Region, non-agriculture, 1989 to July 9, 2026 |
| URL | https://openstat.psa.gov.ph/PXWeb/pxweb/en/DB/DB__2M__PI__CPI__2018NEW/0012M4ACP22.px/ | https://nwpc.dole.gov.ph/summary-of-daily-minimum-wage-rates-per-wage-order-by-region-non-agriculture-1989-present/ |
| Access date | 2 Oct 2026 | 2026-12-04 |
| File in `data/raw/` | `psa_cpi_by_commodity_2018_2026.csv` | `Summary-of-DMWR-per-Wage-Order-by-Region_Non-Agriculture-1989-to-July-9_2026.pdf` (edition of July 9, 2026) |
| Coverage | Jan 2018 to Aug 2026; Philippines plus 18 regions; 14 items (all items + 13 groups) | Wage orders by region from RA 6727 (1989) to July 2026, with a few future-dated tranches |
| Licence | Government open data | Public domain, as stated by NWPC |

Raw files are never modified. The data contains no personal information.

## 2. Raw file facts

- **CPI CSV:** 266 rows (19 locations x 14 items). The file has a title line above the header, uses `..` for missing values, and has a region name that starts with `..`. It has 1,330 missing cells. All of them are the empty columns after Aug 2026 (Sep, Oct, Nov, Dec 2026 and 2026 Ave, 266 rows each). There are no missing values inside Jan 2018 to Aug 2026 and no duplicate rows.
- **Wage PDF:** 10 pages, 648 text lines, 559 wage records after joining wrapped lines. Page 10 holds only the footnotes.

## 3. Cleaned tables (see `docs/data_contract.md`)

| Table | Rows | Columns |
|---|---|---|
| `cpi_long` | 27,664 = 19 locations x 14 items x 104 months | region, commodity_code, commodity_group, year_month (YYYY-MM), cpi_index |
| `wage_orders` | 162, 17 regions | region, wage_order, effective_date, total_low, total_high, date_inferred |
| `monthly` | 1,768 = 17 regions x 104 months | region, year_month, cpi_all_items, wage_low, wage_high, real_wage_low, order_id |

The commodity code is a two-digit string; `"00"` is ALL ITEMS, `"01"` to `"13"` are the commodity groups.

## 4. Cleaning rules

**CPI**
1. Strip the leading `..` from region names and map every name to a region key through one crosswalk. An unknown name raises an error.
2. Split the commodity text into code and group.
3. Drop the annual "Ave" columns.
4. Reshape from wide to long and convert `2018 Jan` to `2018-01`.
5. Cut at Aug 2026, which removes the empty months. Nothing is imputed.

**Wage**
1. Join wrapped lines into one record per row and skip page headers and footnotes.
2. Remove footnote asterisks from region names (`CAR *`, `ARMM**`, `IV-A****`, `BARMM*****`, `XIII***`).
3. Map region labels to the keys in the data contract (see section 5).
4. When a line has an issued date and an effectivity date, the **last** date on the line is the effectivity date.
5. Parse the TOTAL column. The **lower bound** of the range is used for wages (`total_low`). Integer ranges such as `285-366` and stray spaces such as `313.00- 350.00` are accepted.
6. Two relative dates ("3 months after effectivity", "6 months after effectivity of 1st tranche") are computed and flagged `date_inferred = True`. Only one lies in the study window (IV-A, Dec 30, 2022).
7. Each region keeps its last order before Jan 2018 (the starting wage) and everything after it. Some regions start in 2016 (I, IX, XII, BARMM) because their last pre-2018 order took effect then.
8. Rows dated after Aug 2026 (NCR Jan 2027, V Dec 2026, XI Sep 2026) are kept in `wage_orders` and dropped by the integration step.

## 5. Region mapping decisions

These are decisions or inferences, not facts stated in the sources.

- **ARMM and BARMM are joined as BARMM.** The PDF shows ARMM (to WO 17, June 15, 2018) and then BARMM (WO 01 from Jan 1, 2020). The CPI has only BARMM. Joining them gives one continuous series for the whole window. This is a decision of the group. The latest BARMM row is WO 04, 386.00-411.00, effective July 17, 2025 (page 9). It was checked against the PDF: its region cell is empty, so it continues the BARMM block from page 8.
- **CMR is Region XII and CARAGA is Region XIII.** Both mappings are printed in the PDF itself. `CMR` and `XII` are printed together as one label at the top of the block that begins at the bottom of page 7 and ends at the top of page 8 (last row Dec 15, 2025, 460.00). `CARAGA` is printed above `XIII***` at the top of the block on page 8 (first row `RA 6727 July 1, 1989`, last row `WO 20`, May 1, 2026, 475.00). The `***` points to the footnote about the creation of Caraga. The two names in each label describe the same block of rows, so CMR is mapped to XII and CARAGA to XIII. Checked against the PDF by the position of each label on pages 7 and 8. The only inference is that a label belongs to the rows beneath it, which the layout makes very likely.
- **MIMAROPA is IV-B.** The PDF prints `IV-B****` with `(MIMAROPA)`. CALABARZON is IV-A.
- **IV-B row "under WO IV-B-08 (P283+11)".** This text appears on the Feb 1, 2019 row, which follows WO IV-B-09. The row is treated as a tranche of WO IV-B-09. The amount 283 + 11 = 294 matches the row's 294.00 wage, which supports this reading, but it is an inference. Treating it as WO IV-B-08 would make the order sequence 08, 09, 08.
- **Old Region IV** (before the 2002/2005 split) is dropped, because it ends before the study window.

## 6. Known limits

- NIR (Negros Island Region) has CPI but no wage rows. It is listed as an unmatched record in the merge.
- `PHILIPPINES` is in the CPI only (the national series, used for the group weights). It has no wage rows.
- The CPI is 100 in each region's own 2018, so index levels cannot be compared across regions. Only changes can.
- An order that takes effect mid-month applies to that whole month.
- A wage tranche dated after Aug 2026 is not used.
- One PDF line is not parsed: `WO 04 A 11-Mar-96 April 4 , 1996` (Region IX). The line has no amounts. It is from 1996, before the study window, so it does not affect any result.
- The wage rule uses the lower bound of the range, which is our convention. The upper bound would give different levels.
- BARMM WO 05 may be missing from the July 9, 2026 edition of the PDF.

## 7. Checks done

| Check | CPI | Wage |
|---|---|---|
| Rows before | 266 | 559 records |
| Rows after | 27,664 | 162 (parsed 558, unparsed 1) |
| Missing before | 1,330 | not applicable |
| Missing after | 0 | 0 |
| Duplicates after | 0 (region, item, month) | 0 (region, effective date) |
| Relative dates inferred | not applicable | 2 (1 in the window) |

Other checks, all in `tests/test_cleaning.py`: every key in the data contract appears in the wage table; dates are in order within each region since 2017; `total_low` never decreases since 2017; no order id appears again after another order; every region has a row before 2018 as its starting wage.
