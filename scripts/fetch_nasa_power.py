"""
Download daily weather for Indian data-centre cities from NASA POWER.

Source : NASA POWER Daily API (https://power.larc.nasa.gov/docs/services/api/temporal/daily/)
Licence: free, no API key needed. Cite NASA POWER in any output.

Parameters
  T2M      air temperature at 2 m, daily mean (deg C)
  T2M_MAX  daily maximum (deg C)
  T2M_MIN  daily minimum (deg C)
  RH2M     relative humidity at 2 m (%)
  T2MWET   wet-bulb temperature at 2 m (deg C)  <- drives cooling-tower evaporation
  T2MDEW   dew point at 2 m (deg C)
  QV2M     specific humidity at 2 m (g/kg)
  PRECTOTCORR  precipitation (mm/day)
  WS2M     wind speed at 2 m (m/s)

Usage
  pip install requests pandas
  python fetch_nasa_power.py                     # 2014-01-01 .. last full year
  python fetch_nasa_power.py --start 2010 --end 2025

Output
  data/raw/nasa_power/<city>.csv      one file per city, as returned (header stripped)
  data/processed/weather_daily.csv    all cities in one long table
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import pathlib
import time

import pandas as pd
import requests

API = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = ["T2M", "T2M_MAX", "T2M_MIN", "RH2M", "T2MWET", "T2MDEW", "QV2M", "PRECTOTCORR", "WS2M"]

# City-centre coordinates (approximate; POWER resolution is ~0.5 x 0.625 deg, so
# moving a few km makes no difference). Data-centre clusters noted for context.
CITIES = {
    "Mumbai":    {"lat": 19.0760, "lon": 72.8777, "state": "Maharashtra",   "note": "Navi Mumbai / Airoli / Powai clusters"},
    "Chennai":   {"lat": 13.0827, "lon": 80.2707, "state": "Tamil Nadu",    "note": "Ambattur / Siruseri / Oragadam"},
    "Hyderabad": {"lat": 17.3850, "lon": 78.4867, "state": "Telangana",     "note": "Gachibowli / Shamshabad"},
    "Noida":     {"lat": 28.5355, "lon": 77.3910, "state": "Uttar Pradesh", "note": "Gautam Buddh Nagar district"},
}

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "nasa_power"
OUT = ROOT / "data" / "processed"


def fetch_city(name: str, lat: float, lon: float, start: str, end: str) -> pd.DataFrame:
    q = {
        "parameters": ",".join(PARAMS),
        "community": "RE",          # renewable-energy community: SI units
        "latitude": lat,
        "longitude": lon,
        "start": start,
        "end": end,
        "format": "CSV",
        "time-standard": "LST",     # local solar time, so days line up with Indian calendar days
    }
    for attempt in range(4):
        r = requests.get(API, params=q, timeout=180)
        if r.status_code == 200:
            break
        time.sleep(5 * (attempt + 1))
    r.raise_for_status()
    text = r.text
    # CSV has a metadata header ending with "-END HEADER-"
    body = text.split("-END HEADER-", 1)[-1].lstrip()
    (RAW / f"{name.lower()}.csv").write_text(body)
    df = pd.read_csv(io.StringIO(body))
    df["date"] = pd.to_datetime(dict(year=df.YEAR, month=df.MO, day=df.DY))
    df = df.drop(columns=["YEAR", "MO", "DY"])
    df = df.replace(-999.0, pd.NA)  # POWER fill value
    df.insert(0, "city", name)
    df.insert(1, "state", CITIES[name]["state"])
    df.insert(2, "lat", lat)
    df.insert(3, "lon", lon)
    return df[["city", "state", "lat", "lon", "date", *PARAMS]]


def main() -> None:
    last_full_year = dt.date.today().year - 1
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2014)
    ap.add_argument("--end", type=int, default=last_full_year)
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    frames = []
    for name, c in CITIES.items():
        print(f"fetching {name} {a.start}-{a.end} ...", flush=True)
        frames.append(fetch_city(name, c["lat"], c["lon"], f"{a.start}0101", f"{a.end}1231"))
        time.sleep(1)  # be polite
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(OUT / "weather_daily.csv", index=False)

    # Quick summary useful for the cooling analysis
    df["year"] = df.date.dt.year
    summ = (df.groupby(["city", "year"])
              .agg(t2m_mean=("T2M", "mean"), t2m_max_p99=("T2M_MAX", lambda s: s.quantile(.99)),
                   rh_mean=("RH2M", "mean"), wetbulb_mean=("T2MWET", "mean"),
                   wetbulb_max=("T2MWET", "max"), days_wetbulb_ge_26=("T2MWET", lambda s: int((s >= 26).sum())),
                   precip_total_mm=("PRECTOTCORR", "sum"))
              .round(2).reset_index())
    summ.to_csv(OUT / "weather_annual_summary.csv", index=False)
    print(f"wrote {len(df):,} rows -> {OUT/'weather_daily.csv'}")
    print(f"wrote {len(summ)} rows -> {OUT/'weather_annual_summary.csv'}")


if __name__ == "__main__":
    main()
