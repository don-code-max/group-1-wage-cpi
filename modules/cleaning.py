
import re
import logging
import pandas as pd

log = logging.getLogger(__name__)

#CPI

REGION_MAP_CPI = {
    "PHILIPPINES": "PHILIPPINES",
    "National Capital Region (NCR)": "NCR",
    "Cordillera Administrative Region (CAR)": "CAR",
    "Region I (Ilocos Region)": "I",
    "Region II (Cagayan Valley)": "II",
    "Region III (Central Luzon)": "III",
    "Region IV-A (CALABARZON)": "IV-A",
    "MIMAROPA Region": "IV-B",
    "Region V (Bicol Region)": "V",
    "Region VI (Western Visayas)": "VI",
    "Region VII (Central Visayas)": "VII",
    "Region VIII (Eastern Visayas)": "VIII",
    "Region IX (Zamboanga Peninsula)": "IX",
    "Region X (Northern Mindanao)": "X",
    "Region XI (Davao Region)": "XI",
    "Region XII (SOCCSKSARGEN)": "XII",
    "Bangsamoro Autonomous Region in Muslim Mindanao (BARMM)": "BARMM",
    "Region XIII (Caraga)": "XIII",
    "Negros Island Region (NIR)": "NIR",
}

def clean_cpi(df, last_month="2026-08"):
    before = {"rows": len(df), "missing": int(df.isna().sum().sum()),
              "duplicates": int(df.duplicated().sum())}
    df = df.rename(columns={"Geolocation": "region_raw",
                            "Commodity Description": "commodity_raw"}).copy()
    df["region_raw"] = df["region_raw"].str.replace(r"^\.+", "", regex=True).str.strip()
    unknown = set(df["region_raw"]) - set(REGION_MAP_CPI)
    if unknown:
        raise ValueError(f"Regions not in crosswalk: {unknown}")
    df["region"] = df["region_raw"].map(REGION_MAP_CPI)
    parts = df["commodity_raw"].str.extract(r"^\s*(\d+)\s*-\s*(.+?)\s*$")
    df["commodity_code"] = parts[0].str.zfill(2)
    df["commodity_group"] = parts[1]
    df = df.drop(columns=[c for c in df.columns if c.endswith(" Ave")])
    month_cols = [c for c in df.columns if re.fullmatch(r"\d{4} [A-Z][a-z]{2}", c)]
    long = df.melt(id_vars=["region", "commodity_code", "commodity_group"],
                   value_vars=month_cols, var_name="period", value_name="cpi_index")
    long["year_month"] = pd.to_datetime(long["period"], format="%Y %b").dt.strftime("%Y-%m")
    long = long[long["year_month"] <= last_month]
    long["cpi_index"] = pd.to_numeric(long["cpi_index"], errors="coerce")
    out = long[["region", "commodity_code", "commodity_group", "year_month", "cpi_index"]].reset_index(drop=True)
    dups = int(out.duplicated(["region", "commodity_code", "year_month"]).sum())
    after = {"rows": len(out), "missing": int(out["cpi_index"].isna().sum()), "duplicates": dups}
    log.info("CPI before=%s after=%s", before, after)
    return out, before, after


#WAGE

REGION_MAP_WAGE = {
    "NCR": "NCR", "CAR": "CAR", "I": "I", "II": "II", "III": "III",
    "IV": "IV",           
    "IV-A": "IV-A", "IV-B": "IV-B", "V": "V", "VI": "VI", "VII": "VII",
    "VIII": "VIII", "IX": "IX", "X": "X", "XI": "XI",
    "CMR": "XII", "XII": "XII",           
    "CARAGA": "XIII", "XIII": "XIII",      
    "ARMM": "BARMM", "BARMM": "BARMM",     
}

HEADER_STARTS = ("BASIC WAGE", "DAILY MINIMUM", "NON-AGRICULTURE", "1989 -",
                 "AMOUNT", "REGION RA/WO")
REGION_RE = re.compile(
    r"^(NCR|CARAGA|CAR|CMR|BARMM|ARMM|IV-A|IV-B|XIII|XII|XI|IX|X|VIII|VII|VI|V|IV|III|II|I)"
    r"(?:\s*\*+)?(?=\s|$)")
ALIAS_NOTE_RE = re.compile(r"^\((?:CALABARZON|MIMAROPA)\)\s*")
UNDER_RE = re.compile(r"^\(?under\s+WO\s+([A-Za-z0-9-]+)\)?", re.I)
RA_RE = re.compile(r"^RA\s*6727")
WO_RE = re.compile(r"^WO\s+([A-Za-z0-9-]+)(?:\s+([A-Za-z])/?(?=\s))?")
REL_RE = re.compile(r"(\d+)\s+months?\s+after", re.I)
DATE_RE = re.compile(
    r"(?P<d1>\d{1,2})-(?P<m1>[A-Za-z]{3})-(?P<y1>\d{2})\b"
    r"|(?P<m2>[A-Za-z]{3,9})\s*[.,]?\s*(?P<d2>\d{1,2})\s*[,/]?\s*(?P<y2>\d{4})")
MONTHS = {m: i for i, m in enumerate(
    ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"], 1)}
COMPLETE_RE = re.compile(r"\d(?:[\d.]*)(?:-[\d.]+)?\s*$")

def parse_dates(text):
    """Return every valid date found in the text, in order."""
    out = []
    for m in DATE_RE.finditer(text):
        if m.group("d1"):
            mon, day, yr = m.group("m1"), int(m.group("d1")), int(m.group("y1"))
            yr += 2000 if yr < 50 else 1900
            end = m.end()
        else:
            mon, day, yr = m.group("m2"), int(m.group("d2")), int(m.group("y2"))
            end = m.end()
        mon = MONTHS.get(mon[:3].lower())
        if mon is None:
            continue
        try:
            out.append((pd.Timestamp(yr, mon, day), end))
        except ValueError:
            continue
    return out

def parse_total(tail):
    """Last numeric token of the line is the TOTAL column -> (low, high)."""
    tail = re.sub(r"(\d)-\.(\d)", r"\1.\2", tail)       # '208-.00-250.00' typo
    tokens = [t for t in tail.split() if re.search(r"\d", t)]
    if not tokens:
        return None
    nums = re.findall(r"\d+(?:\.\d+)?", tokens[-1])
    if not nums or len(nums) > 2:
        return None
    low = float(nums[0]); high = float(nums[-1])
    return low, high

def merge_records(lines):
    """Join wrapped lines into one record per wage row."""
    records, pending = [], ""
    for page, ln in lines:
        if ln.startswith("SOURCE"):
            break
        if ln.startswith(HEADER_STARTS):
            continue
        pending = f"{pending} {ln}".strip()
        if COMPLETE_RE.search(pending) or REGION_RE.fullmatch(pending):
            records.append(pending); pending = ""
    if pending:
        records.append(pending)
    return records

def clean_wage(lines):
    """lines: list of (page, text) from acquisition.load_wage_lines."""
    records = merge_records(lines)
    region = order = None
    rows, unparsed = [], []
    for rec in records:
        text = rec
        m = REGION_RE.match(text)
        if m:
            region = REGION_MAP_WAGE[m.group(1)]
            text = text[m.end():].strip()
            if not text:
                continue
        text = ALIAS_NOTE_RE.sub("", text)
        for rx in (RA_RE, UNDER_RE, WO_RE):
            om = rx.match(text)
            if om:
                if rx is RA_RE:
                    order = "RA 6727"
                elif rx is UNDER_RE:
                    # "under WO ..." is a note on an extra tranche, not a new order; keep the order in force
                    pass
                else:
                    order = f"WO {om.group(1).upper()}" + (om.group(2).upper() if om.group(2) else "")
                text = text[om.end():].strip()
                break
        dates = parse_dates(text)
        rel = REL_RE.search(text)
        inferred = False
        if dates:
            eff, end = dates[-1]                    
            tail = text[end:]
            inferred = bool(rel)
        elif rel and rows and rows[-1]["region"] == region:
            eff = rows[-1]["effective_date"] + pd.DateOffset(months=int(rel.group(1)))
            tail = text[rel.end():]
            inferred = True
        else:
            unparsed.append(rec); continue
        total = parse_total(tail)
        if region is None or order is None or total is None:
            unparsed.append(rec); continue
        rows.append({"region": region, "wage_order": order, "effective_date": eff,
                     "total_low": total[0], "total_high": total[1], "date_inferred": inferred})
    df = pd.DataFrame(rows)
    df = df[df["region"] != "IV"]

    start = pd.Timestamp("2018-01-01")
    keep = []
    for r, g in df.groupby("region"):
        pre = g[g["effective_date"] < start]["effective_date"]
        cut = pre.max() if len(pre) else g["effective_date"].min()
        keep.append(g[g["effective_date"] >= cut])
    out = pd.concat(keep).sort_values(["region", "effective_date"]).reset_index(drop=True)
    stats = {"records": len(records), "parsed": len(rows), "unparsed": len(unparsed),
             "inferred": int(df["date_inferred"].sum()), "kept": len(out)}
    log.info("wage cleaning: %s", stats)
    return out, stats, unparsed