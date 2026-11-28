"""
Monthly weather climatology (2015-2024) for every data-centre location, from NASA POWER.

Source : NASA POWER Daily API (https://power.larc.nasa.gov/docs/services/api/temporal/daily/)
         community=RE, parameters T2M, T2M_MAX, RH2M, T2MWET, time-standard=LST.
Licence: free, no API key needed. Cite NASA POWER in any output.

For each point and calendar month:
  t2m, t2m_max, rh, wetbulb   10-year mean of the daily values
  days_wb_ge24 / days_wb_ge26 mean (over the 10 years) of the number of days in that
                              month with T2MWET >= 24 C / >= 26 C

Usage
  pip install requests pandas
  python scripts/fetch_power_climatology.py

Output
  data/processed/weather_dc_monthly_climatology.csv
"""
from __future__ import annotations

import io
import pathlib
import sys
import time

import pandas as pd
import requests

API = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = ["T2M", "T2M_MAX", "RH2M", "T2MWET"]
START, END = "20150101", "20241231"

POINTS = [  # state, district, lat, lon
    ("Andhra Pradesh", "Guntur", 16.421, 80.558),
    ("Andhra Pradesh", "Visakhapatnam", 17.69, 83.22),
    ("Bihar", "Gaya", 24.70, 84.99),
    ("Bihar", "Patna", 25.633, 85.106),
    ("Delhi", "New Delhi", 28.63, 77.208),
    ("Delhi", "South Delhi", 28.541, 77.239),
    ("Gujarat", "Gandhinagar", 23.163, 72.686),
    ("Gujarat", "Jamnagar", 22.47, 70.06),
    ("Haryana", "Gurugram", 28.379, 76.902),
    ("Karnataka", "Bengaluru Rural", 13.20, 77.70),
    ("Karnataka", "Bengaluru Urban", 12.95, 77.718),
    ("Madhya Pradesh", "Indore", 22.686, 75.872),
    ("Maharashtra", "Mumbai City", 18.976, 72.833),
    ("Maharashtra", "Mumbai Suburban", 19.109, 72.894),
    ("Maharashtra", "Nashik", 19.996, 73.747),
    ("Maharashtra", "Pune", 18.586, 73.812),
    ("Maharashtra", "Raigad", 18.997, 73.112),
    ("Maharashtra", "Thane", 19.137, 73.011),
    ("Odisha", "Khordha", 20.341, 85.803),
    ("Punjab", "Sahibzada Ajit Singh Nagar", 30.70, 76.72),
    ("Rajasthan", "Jaipur", 26.772, 75.845),
    ("Tamil Nadu", "Chengalpattu", 12.829, 80.219),
    ("Tamil Nadu", "Chennai", 13.09, 80.186),
    ("Tamil Nadu", "Kancheepuram", 12.901, 79.81),
    ("Telangana", "Ranga Reddy", 17.443, 78.373),
    ("Uttar Pradesh", "Gautam Buddha Nagar", 28.571, 77.395),
    ("Uttar Pradesh", "Lucknow", 26.867, 81.013),
    ("West Bengal", "Hooghly", 22.90, 88.40),
    ("West Bengal", "Kolkata", 22.588, 88.393),
    ("West Bengal", "North 24 Parganas", 22.602, 88.463),
]

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "weather_dc_monthly_climatology.csv"


def fetch(lat: float, lon: float) -> pd.DataFrame:
    q = {"parameters": ",".join(PARAMS), "community": "RE", "latitude": lat, "longitude": lon,
         "start": START, "end": END, "format": "CSV", "time-standard": "LST"}
    r = requests.get(API, params=q, timeout=180)
    r.raise_for_status()
    body = r.text.split("-END HEADER-", 1)[-1].lstrip()
    df = pd.read_csv(io.StringIO(body))
    df["date"] = pd.to_datetime(dict(year=df.YEAR, month=df.MO, day=df.DY))
    df[PARAMS] = df[PARAMS].mask(df[PARAMS] <= -999)  # POWER fill value
    return df


def climatology(df: pd.DataFrame) -> pd.DataFrame:
    df = df.assign(year=df.date.dt.year, month=df.date.dt.month,
                   ge24=(df.T2MWET >= 24).where(df.T2MWET.notna()),
                   ge26=(df.T2MWET >= 26).where(df.T2MWET.notna()))
    means = df.groupby("month")[PARAMS].mean()
    counts = (df.groupby(["year", "month"])[["ge24", "ge26"]].sum(min_count=1)
                .groupby("month").mean())
    out = means.join(counts).reset_index()
    return out.rename(columns={"T2M": "t2m", "T2M_MAX": "t2m_max", "RH2M": "rh", "T2MWET": "wetbulb",
                               "ge24": "days_wb_ge24", "ge26": "days_wb_ge26"})


def main() -> None:
    frames, failed = [], []
    for state, district, lat, lon in POINTS:
        df = None
        for attempt in range(3):  # first try + 2 retries
            try:
                print(f"fetching {district} ({lat},{lon}) try {attempt + 1}", flush=True)
                df = fetch(lat, lon)
                break
            except Exception as e:  # noqa: BLE001
                print(f"  error: {e}", flush=True)
                time.sleep(5 * (attempt + 1))
        time.sleep(1.5)  # be polite
        if df is None:
            failed.append((state, district))
            continue
        n_missing = int(df[PARAMS].isna().sum().sum())
        if n_missing or len(df) != 3653:
            print(f"  QA {district}: {len(df)} days, {n_missing} missing values", flush=True)
        c = climatology(df)
        c.insert(0, "state", state)
        c.insert(1, "district", district)
        c.insert(2, "lat", lat)
        c.insert(3, "lon", lon)
        frames.append(c)
    out = pd.concat(frames, ignore_index=True)
    cols = ["state", "district", "lat", "lon", "month", "t2m", "t2m_max", "rh", "wetbulb",
            "days_wb_ge24", "days_wb_ge26"]
    out[cols].round(2).to_csv(OUT, index=False)
    print(f"wrote {len(out)} rows -> {OUT}")
    if failed:
        print("FAILED:", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
