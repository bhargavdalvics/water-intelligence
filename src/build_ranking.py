"""Join data centres, weather and groundwater, then score and rank water risk.

Inputs (data/processed/):
  india_data_centres.csv               161 data centres with district and capacity
  weather_dc_monthly_climatology.csv   NASA POWER 2015-2024 monthly means per district
  groundwater_districts.csv            CGWB 2024 district groundwater assessment

Outputs (outputs/):
  dc_water_risk_ranking.csv      one row per data centre, ranked
  district_water_risk.csv        one row per district with data centres
  district_monthly_wue.csv       modelled WUE and PUE per district and month
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from cooling_model import CoolingAssumptions, site_wue

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

LOAD_FACTOR = 0.70          # average IT load as a share of stated IT capacity
CAPACITY_CAP_MW = 300.0     # stated campus/programme totals above this are capped
SIZE_CLASS_DEFAULT_MW = {"Small (<10 MW)": 4.0, "Large (10-50 MW)": 24.5, "Hyperscale (>=50 MW)": 120.0}
UNKNOWN_SIZE_MW = 10.0

# Risk-index weights (sum to 1)
W_GROUNDWATER = 0.55
W_CLIMATE = 0.20
W_CLUSTER = 0.25

# Districts in the data-centre list whose CGWB name differs, or that need a
# stand-in because CGWB gives no stage value (Kolkata) or the district is not
# determined in the source list.
CGWB_ALIASES = {
    ("Maharashtra", "Mumbai City"): "Mumbai",
    ("Maharashtra", "Mumbai Suburban"): "Mumbai Sub",
    ("Telangana", "Ranga Reddy"): "Rangareddy",
    ("Uttar Pradesh", "Gautam Buddha Nagar"): "G.B.Nagar",
    ("Haryana", "Gurugram"): "Gurgaon",
    ("Punjab", "Sahibzada Ajit Singh Nagar"): "Sas Nagar",
    ("West Bengal", "Hooghly"): "Hugli",
    ("Odisha", "Khordha"): "Khurda",
    ("Delhi", "South Delhi"): "South",
}
FALLBACK_DISTRICT = {
    # (state, city) -> district used when the source list says "Not determined"
    ("Maharashtra", "Navi Mumbai"): "Thane",
    ("Maharashtra", "Mumbai"): "Mumbai Suburban",
    ("Tamil Nadu", "Chennai"): "Chennai",
    ("Telangana", "Hyderabad"): "Ranga Reddy",
    ("West Bengal", "Kolkata"): "North 24 Parganas",
}
GROUNDWATER_STAND_IN = {
    # CGWB publishes no stage of extraction for Kolkata; New Town / Salt Lake,
    # where most Kolkata data centres sit, is in North 24 Parganas.
    ("West Bengal", "Kolkata"): ("West Bengal", "North 24 Parganas"),
}
# Coordinates for districts where the list has no facility coordinates
DISTRICT_COORDS = {
    ("Andhra Pradesh", "Visakhapatnam"): (17.69, 83.22),
    ("Bihar", "Gaya"): (24.70, 84.99),
    ("Gujarat", "Jamnagar"): (22.47, 70.06),
    ("Karnataka", "Bengaluru Rural"): (13.20, 77.70),
    ("Punjab", "Sahibzada Ajit Singh Nagar"): (30.70, 76.72),
    ("West Bengal", "Hooghly"): (22.90, 88.40),
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


DAYS_IN_MONTH = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])


def load_data_centres() -> pd.DataFrame:
    dc = pd.read_csv(DATA / "india_data_centres.csv")
    dc["district_source"] = dc["district"]
    dc["district_assumed"] = False
    nd = dc["district"].eq("Not determined") | dc["district"].isna()
    for i in dc.index[nd]:
        key = (dc.at[i, "state"], dc.at[i, "city"])
        if key in FALLBACK_DISTRICT:
            dc.at[i, "district"] = FALLBACK_DISTRICT[key]
            dc.at[i, "district_assumed"] = True

    # Capacity used for water estimates
    cap = dc["capacity_mw"].copy()
    basis = np.where(cap.notna(), "stated", None)
    imputed = cap.isna() & dc["size_class"].notna()
    cap[imputed] = dc.loc[imputed, "size_class"].map(SIZE_CLASS_DEFAULT_MW)
    basis = np.where(imputed, "size-class median", basis)
    unknown = cap.isna()
    cap[unknown] = UNKNOWN_SIZE_MW
    basis = np.where(unknown, "assumed 10 MW", basis)
    capped = cap > CAPACITY_CAP_MW
    cap[capped] = CAPACITY_CAP_MW
    basis = np.where(capped, f"capped at {CAPACITY_CAP_MW:.0f} MW", basis)
    dc["it_mw_used"] = cap
    dc["capacity_used_basis"] = basis
    return dc


def model_weather(a: CoolingAssumptions = CoolingAssumptions()) -> tuple[pd.DataFrame, pd.DataFrame]:
    w = pd.read_csv(DATA / "weather_dc_monthly_climatology.csv")
    r = site_wue(w["t2m"].values, w["rh"].values, w["wetbulb"].values, a)
    for k, v in r.items():
        w[k] = np.round(v, 3)
    w["days"] = DAYS_IN_MONTH[w["month"].values - 1]

    def summarise(g: pd.DataFrame) -> pd.Series:
        wt = g["days"]
        return pd.Series({
            "lat": g["lat"].iloc[0],
            "lon": g["lon"].iloc[0],
            "t2m_annual": np.average(g["t2m"], weights=wt),
            "rh_annual": np.average(g["rh"], weights=wt),
            "wetbulb_annual": np.average(g["wetbulb"], weights=wt),
            "days_wb_ge26": g["days_wb_ge26"].sum(),
            "wue_annual": np.average(g["wue_l_per_kwh"], weights=wt),
            "wue_peak_month": g["wue_l_per_kwh"].max(),
            "peak_month": int(g.loc[g["wue_l_per_kwh"].idxmax(), "month"]),
            "pue_annual": np.average(g["pue"], weights=wt),
        })

    annual = w.groupby(["state", "district"]).apply(summarise, include_groups=False).reset_index()
    return w, annual


def load_groundwater() -> pd.DataFrame:
    gw = pd.read_csv(DATA / "groundwater_districts.csv")
    gw["state"] = gw["state"].str.replace("&amp;", "&", regex=False)
    # Rows with no extractable resource (Kolkata, South 24 Parganas, Nagapattinam,
    # J&K placeholders) carry zeros or blanks, not real values
    missing = ~(gw["extractable_resource_ham"] > 0)
    num = ["extractable_resource_ham", "total_extraction_ham", "extraction_industrial_ham",
           "extraction_domestic_ham", "stage_of_extraction_pct"]
    gw.loc[missing, num] = np.nan
    gw.loc[missing, "category"] = "No data"
    gw["key"] = gw["state"].map(norm) + "|" + gw["district"].map(norm)
    return gw


def gw_key(state: str, district: str) -> str:
    if (state, district) in GROUNDWATER_STAND_IN:
        state, district = GROUNDWATER_STAND_IN[(state, district)]
    name = CGWB_ALIASES.get((state, district), district)
    return norm(state) + "|" + norm(name)


def tier(score: float) -> str:
    if pd.isna(score):
        return "No data"
    if score >= 70:
        return "Very high"
    if score >= 50:
        return "High"
    if score >= 30:
        return "Medium"
    return "Low"


def build(a: CoolingAssumptions = CoolingAssumptions()):
    dc = load_data_centres()
    monthly, climate = model_weather(a)
    gw = load_groundwater()

    dc = dc.merge(climate, on=["state", "district"], how="left", suffixes=("", "_district"))
    dc["gw_key"] = [gw_key(s, d) for s, d in zip(dc["state"], dc["district"])]
    gw_cols = ["key", "district", "extractable_resource_ham", "total_extraction_ham",
               "extraction_industrial_ham", "extraction_domestic_ham", "stage_of_extraction_pct", "category"]
    dc = dc.merge(gw[gw_cols].rename(columns={"district": "cgwb_district"}),
                  left_on="gw_key", right_on="key", how="left").drop(columns=["key"])
    dc["gw_stand_in"] = [(s, d) in GROUNDWATER_STAND_IN for s, d in zip(dc["state"], dc["district"])]

    # Fill map coordinates
    for i in dc.index[dc["latitude"].isna()]:
        lat, lon = dc.at[i, "lat"], dc.at[i, "lon"]
        dc.at[i, "latitude"], dc.at[i, "longitude"] = lat, lon
        dc.at[i, "coord_precision"] = "District centroid (assumed)"

    # Annual water if cooled by evaporative towers (megalitres per year)
    dc["water_ml_per_year"] = dc["it_mw_used"] * LOAD_FACTOR * 8760 * dc["wue_annual"] / 1000.0
    # The same volume in hectare-metres, the CGWB unit (1 ham = 10 ML)
    dc["water_ham_per_year"] = dc["water_ml_per_year"] / 10.0

    # District cluster pressure: all data centres in a district vs that district's
    # annual extractable groundwater
    cl = dc.groupby("gw_key")["water_ham_per_year"].sum().rename("cluster_water_ham")
    dc = dc.join(cl, on="gw_key")
    dc["cluster_share_of_resource_pct"] = 100 * dc["cluster_water_ham"] / dc["extractable_resource_ham"]

    # Scores 0-1
    dc["score_groundwater"] = np.clip(dc["stage_of_extraction_pct"] / 150.0, 0, 1)
    dc["score_climate"] = np.clip((dc["wue_annual"] - 1.5) / (2.5 - 1.5), 0, 1)
    dc["score_cluster"] = np.clip(dc["cluster_share_of_resource_pct"] / 2.0, 0, 1)
    dc["water_risk_index"] = 100 * (W_GROUNDWATER * dc["score_groundwater"]
                                    + W_CLIMATE * dc["score_climate"]
                                    + W_CLUSTER * dc["score_cluster"])
    dc["risk_tier"] = dc["water_risk_index"].map(tier)

    dc = dc.sort_values(["water_risk_index", "water_ml_per_year"], ascending=False).reset_index(drop=True)
    dc.insert(0, "rank", np.arange(1, len(dc) + 1))
    dc.loc[dc["water_risk_index"].isna(), "rank"] = np.nan

    ranking_cols = [
        "rank", "dc_id", "name", "operator", "city", "district", "state", "status",
        "latitude", "longitude", "coord_precision",
        "it_mw_used", "capacity_used_basis",
        "t2m_annual", "rh_annual", "wetbulb_annual", "days_wb_ge26",
        "wue_annual", "wue_peak_month", "peak_month", "pue_annual",
        "water_ml_per_year", "cgwb_district", "stage_of_extraction_pct", "category",
        "cluster_share_of_resource_pct",
        "score_groundwater", "score_climate", "score_cluster",
        "water_risk_index", "risk_tier", "district_assumed", "gw_stand_in", "source_url",
    ]
    ranking = dc[ranking_cols].round(3)

    district = (dc.groupby(["state", "district"]).agg(
        data_centres=("dc_id", "count"),
        it_mw_used=("it_mw_used", "sum"),
        water_ml_per_year=("water_ml_per_year", "sum"),
        wue_annual=("wue_annual", "first"),
        wue_peak_month=("wue_peak_month", "first"),
        peak_month=("peak_month", "first"),
        wetbulb_annual=("wetbulb_annual", "first"),
        days_wb_ge26=("days_wb_ge26", "first"),
        stage_of_extraction_pct=("stage_of_extraction_pct", "first"),
        category=("category", "first"),
        extractable_resource_ham=("extractable_resource_ham", "first"),
        cluster_share_of_resource_pct=("cluster_share_of_resource_pct", "first"),
        water_risk_index=("water_risk_index", "max"),
        lat=("latitude", "mean"),
        lon=("longitude", "mean"),
    ).reset_index().sort_values("water_risk_index", ascending=False))
    district["risk_tier"] = district["water_risk_index"].map(tier)
    district = district.round(3)

    return ranking, district, monthly


def main():
    OUT.mkdir(exist_ok=True)
    ranking, district, monthly = build()
    ranking.to_csv(OUT / "dc_water_risk_ranking.csv", index=False)
    district.to_csv(OUT / "district_water_risk.csv", index=False)
    monthly.to_csv(OUT / "district_monthly_wue.csv", index=False)
    print(f"{len(ranking)} data centres ranked; {ranking['water_risk_index'].isna().sum()} without a score")
    print(district[["state", "district", "data_centres", "wue_annual", "stage_of_extraction_pct",
                    "category", "cluster_share_of_resource_pct", "water_risk_index", "risk_tier"]].to_string(index=False))


if __name__ == "__main__":
    main()
