"""
Download CGWB "National Compilation on Dynamic Ground Water Resources of India, 2024"
and extract Annexure II (district-wise availability, extraction and stage of extraction).

Source : Central Ground Water Board, https://cgwb.gov.in/cgwbpnm/publication-detail/1326
Units  : ham (hectare-metre) except stage of extraction (%).

Why the PDF: INGRES (ingres.iith.ac.in) did not resolve from this machine, so the
published national compilation is the reproducible public source.

Output
  data/raw/cgwb/cgwb_dgwr_2024_national_compilation.pdf
  data/raw/cgwb/compilation_2024_district.csv

Categorization is not printed per district in Annexure II (CGWB categorises blocks,
see Annexure III). It is derived here from stage of extraction with CGWB thresholds:
  <=70 Safe, >70-90 Semi-Critical, >90-100 Critical, >100 Over-Exploited.
"""
from __future__ import annotations

import pathlib
import re

import pandas as pd
import pdfplumber
import requests

URL = "https://cgwb.gov.in/cgwbpnm/download/1326"
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "cgwb"
PDF = RAW / "cgwb_dgwr_2024_national_compilation.pdf"
OUT = RAW / "compilation_2024_district.csv"
YEAR = 2024

COLS = [
    "S.No", "District",
    "Monsoon Recharge from Rainfall", "Monsoon Recharge from Other Sources",
    "Non-monsoon Recharge from Rainfall", "Non-monsoon Recharge from Other Sources",
    "Total Annual Ground Water Recharge", "Total Natural Discharges",
    "Annual Extractable Ground Water Resource",
    "Irrigation Extraction", "Industrial Extraction", "Domestic Extraction", "Total Extraction",
    "Annual GW Allocation for Domestic Use as on 2025",
    "Net Ground Water Availability for Future Use",
    "Stage of Ground Water Extraction (%)",
]


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    if PDF.exists() and PDF.stat().st_size > 1_000_000:
        return
    r = requests.get(URL, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise SystemExit(f"{URL} did not return a PDF (content-type {r.headers.get('content-type')})")
    PDF.write_bytes(r.content)


def annexure_pages(pdf) -> range:
    start = end = None
    for i, pg in enumerate(pdf.pages):
        head = (pg.extract_text() or "")[:400].lower()
        if start is None and "annexure - ii" in head and "district-wise" in head:
            start = i + 1
        elif start is not None and "annexure" in head and "iii" in head:
            end = i
            break
    if start is None or end is None:
        raise SystemExit("could not locate Annexure II in the PDF")
    return range(start, end)


def _num(s):
    s = (s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def category(soe):
    if soe is None or pd.isna(soe):
        return None
    if soe <= 70:
        return "Safe"
    if soe <= 90:
        return "Semi-Critical"
    if soe <= 100:
        return "Critical"
    return "Over-Exploited"


def extract() -> pd.DataFrame:
    rows, state = [], None
    with pdfplumber.open(PDF) as pdf:
        for i in annexure_pages(pdf):
            for table in pdf.pages[i].extract_tables():
                for r in table:
                    cells = [(c or "").replace("\n", " ").strip() for c in r]
                    first = cells[0]
                    rest = [c for c in cells[1:] if c]
                    # state heading: one non-empty upper-case cell, no numbers
                    if first and not rest and first.isupper() and "DYNAMIC" not in first:
                        state = first.title()
                        continue
                    if len(cells) < 16 or not re.fullmatch(r"\d+", first) or not cells[1]:
                        continue
                    if re.fullmatch(r"\d+", cells[1]):  # the 1..16 column-number row
                        continue
                    rows.append([state, *cells[:16]])
    df = pd.DataFrame(rows, columns=["State", *COLS])
    for c in COLS[2:]:
        df[c] = df[c].map(_num)
    df.insert(1, "Assessment Year", YEAR)
    df["Categorization"] = df["Stage of Ground Water Extraction (%)"].map(category)
    df["Categorization Source"] = "derived from stage of extraction (CGWB thresholds)"
    return df


def main() -> None:
    download()
    df = extract()
    df.to_csv(OUT, index=False)
    print(f"{len(df)} districts, {df.State.nunique()} states/UTs -> {OUT}")


if __name__ == "__main__":
    main()
