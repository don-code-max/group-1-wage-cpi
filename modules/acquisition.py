"""Acquisition: load the raw CPI CSV and the raw NWPC wage PDF text.

Owner: Don Derek Magpantay.
Raw files in data/raw/ are never modified. Each loader checks its input and
raises a clear error instead of returning bad data.
"""
import logging
from pathlib import Path

import pandas as pd
import pdfplumber

logger = logging.getLogger(__name__)

CPI_LABEL_COLS = ["Geolocation", "Commodity Description"]


def load_cpi(path):
    """Read the PSA OpenSTAT CPI CSV into a wide DataFrame.

    The file has a title line above the header (skiprows=1) and uses '..' for
    missing values. Required: the two label columns and at least one
    'YYYY Mon' monthly column. All value columns must be numeric.

    Parameters
    ----------
    path : str or Path
        Location of the CSV.

    Returns
    -------
    pandas.DataFrame
        One row per (location, commodity item), label columns first.

    Raises
    ------
    FileNotFoundError, ValueError
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"CPI file not found: {path}")

    try:
        df = pd.read_csv(path, skiprows=1, na_values="..")
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise ValueError(f"{path.name} could not be read as the CPI CSV: {exc}") from exc
    df.columns = [str(c).strip() for c in df.columns]

    missing = [c for c in CPI_LABEL_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"CPI file is missing required columns: {missing}")

    value_cols = [c for c in df.columns if c not in CPI_LABEL_COLS]
    month_cols = [c for c in value_cols if not c.endswith("Ave")]
    if not month_cols:
        raise ValueError("CPI file has no monthly value columns")

    not_numeric = [c for c in value_cols if not pd.api.types.is_numeric_dtype(df[c])]
    if not_numeric:
        raise ValueError(f"CPI value columns are not numeric: {not_numeric[:5]}")
    if df.empty:
        raise ValueError("CPI file has no rows")

    logger.info("Loaded CPI %s: %d rows, %d value columns, %d missing cells",
                path.name, len(df), len(value_cols), int(df[value_cols].isna().sum().sum()))
    return df


def load_wage_lines(path):
    """Read the NWPC wage PDF as text lines, one tuple per line.

    Line-based reading is used instead of table extraction because the
    Allowance column has gaps, so table cells do not line up row by row.

    Returns
    -------
    list of (int, str)
        (page number starting at 1, line text), blank lines removed.

    Raises
    ------
    FileNotFoundError, ValueError
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Wage PDF not found: {path}")

    lines = []
    try:
        with pdfplumber.open(path) as pdf:
            for page_no, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                lines.extend((page_no, ln.strip()) for ln in text.splitlines() if ln.strip())
    except Exception as exc:   # pdfminer raises several different error types for bad files
        raise ValueError(f"{path.name} could not be read as a PDF: {exc}") from exc

    if not lines:
        raise ValueError(f"No text could be read from {path.name}")
    if not any("WO" in ln for _, ln in lines):
        raise ValueError(f"{path.name} does not look like the NWPC wage summary (no 'WO' rows)")

    logger.info("Loaded wage PDF %s: %d pages, %d lines", path.name, lines[-1][0], len(lines))
    return lines
