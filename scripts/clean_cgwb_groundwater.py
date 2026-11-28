"""
Turn CGWB / INGRES district-wise groundwater assessment exports into one tidy CSV.

Reads every .xlsx/.xls/.csv in data/raw/cgwb/, finds the header row, maps the CGWB
column names to short names, and writes
  data/processed/groundwater_districts.csv         every district found
  data/processed/groundwater_target_districts.csv  only the data-centre districts
"""
from __future__ import annotations

import pathlib
import re

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "cgwb"
OUT = ROOT / "data" / "processed"

COLUMN_PATTERNS = [
    (r"^s\.?\s*no|sl\.?\s*no|serial", "sno"),
    (r"state", "state"),
    (r"district", "district"),
    (r"assessment\s*year|^year", "assessment_year"),
    (r"total\s*annual\s*ground\s*water\s*recharge|annual\s*gw\s*recharge|total.*recharge", "annual_recharge_ham"),
    (r"annual\s*extractable|net\s*ground\s*water\s*availability|extractable", "extractable_resource_ham"),
    (r"total\s*(annual\s*)?(ground\s*water\s*)?extraction|total\s*extraction|gross\s*.*draft", "total_extraction_ham"),
    (r"irrigation", "extraction_irrigation_ham"),
    (r"industr", "extraction_industrial_ham"),
    (r"domestic", "extraction_domestic_ham"),
    (r"stage\s*of\s*(ground\s*water\s*)?(extraction|development)|soe", "stage_of_extraction_pct"),
    (r"categor", "category"),
    (r"future|availability\s*for\s*future", "future_availability_ham"),
]

TARGETS = {
    ("maharashtra", "mumbai"), ("maharashtra", "mumbai suburban"), ("maharashtra", "thane"),
    ("maharashtra", "raigad"),
    ("tamil nadu", "chennai"), ("tamil nadu", "kancheepuram"), ("tamil nadu", "chengalpattu"),
    ("tamil nadu", "tiruvallur"),
    ("telangana", "hyderabad"), ("telangana", "rangareddy"), ("telangana", "ranga reddy"),
    ("telangana", "medchal-malkajgiri"), ("telangana", "medchal malkajgiri"), ("telangana", "sangareddy"),
    ("uttar pradesh", "gautam buddha nagar"), ("uttar pradesh", "gautam buddh nagar"),
    ("uttar pradesh", "ghaziabad"),
    # spellings used in the CGWB 2024 national compilation PDF
    ("maharashtra", "mumbai sub"), ("uttar pradesh", "g.b.nagar"),
}


def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def _find_header(raw: pd.DataFrame) -> int:
    for i in range(min(len(raw), 30)):
        row = " | ".join(_norm(v) for v in raw.iloc[i].tolist())
        if "district" in row and re.search(r"stage|categor|recharge|extraction", row):
            return i
    raise ValueError("no header row with 'district' found in first 30 rows")


def _flatten_headers(raw: pd.DataFrame, h: int) -> list[str]:
    rows = [raw.iloc[j].ffill().tolist() for j in range(h, min(h + 3, len(raw)))]
    cols = []
    for k in range(raw.shape[1]):
        parts = [_norm(r[k]) for r in rows if _norm(r[k]) not in ("nan", "")]
        cols.append(" ".join(dict.fromkeys(parts)))
    return cols


def _map_columns(cols: list[str]) -> dict[int, str]:
    out, used = {}, set()
    for k, c in enumerate(cols):
        for pat, name in COLUMN_PATTERNS:
            if name not in used and re.search(pat, c):
                out[k] = name
                used.add(name)
                break
    return out


def read_one(path: pathlib.Path) -> pd.DataFrame:
    frames = []
    sheets = (pd.read_excel(path, sheet_name=None, header=None) if path.suffix != ".csv"
              else {"csv": pd.read_csv(path, header=None)})
    for sheet, raw in sheets.items():
        try:
            h = _find_header(raw)
        except ValueError:
            continue
        cols = _flatten_headers(raw, h)
        mapping = _map_columns(cols)
        if "district" not in mapping.values():
            continue
        body = raw.iloc[h + 1:, list(mapping)].copy()
        body.columns = list(mapping.values())
        body = body[body["district"].notna()]
        body = body[~body["district"].astype(str).str.lower().str.contains("total|district|^\\d+$", regex=True)]
        body["source_file"] = path.name
        body["source_sheet"] = sheet
        frames.append(body)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in RAW.glob("*") if p.suffix.lower() in (".xlsx", ".xls", ".csv"))
    if not files:
        raise SystemExit(f"No files in {RAW}. Download them first (README.md, 'Manual downloads').")
    df = pd.concat([read_one(p) for p in files], ignore_index=True)
    if df.empty:
        raise SystemExit("Files found but no district table recognised; check the header patterns.")
    for c in df.columns:
        if c.endswith(("_ham", "_pct")):
            df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ("state", "district", "category"):
        if c in df:
            df[c] = df[c].astype(str).str.strip().str.title()
    df = df.drop(columns=[c for c in ("sno",) if c in df])
    df.to_csv(OUT / "groundwater_districts.csv", index=False)

    key = list(zip(df.get("state", pd.Series([""] * len(df))).str.lower(), df["district"].str.lower()))
    tgt = df[[k in TARGETS for k in key]]
    tgt.to_csv(OUT / "groundwater_target_districts.csv", index=False)
    print(f"{len(df):,} district rows from {len(files)} file(s); {len(tgt)} target-district rows")
    if "state" not in df:
        print("warning: no state column found, so target filtering by (state, district) matched nothing")


if __name__ == "__main__":
    main()
