"""Decision engine behind the Water Risk Checker app.

It reuses the existing model (cooling_model.py) and data pipeline
(build_ranking.py) and adds one new thing: assessing a *proposed* data centre
that does not exist yet.

For a proposed site the user chooses:
  * a district (one of the 30 with NASA POWER weather)
  * IT capacity (MW) and average load
  * a cooling technology
  * a water source
  * cycles of concentration (how many times cooling water is reused)

and gets back its monthly and annual water use, extra electricity, the
district's groundwater status, a 0-100 water risk index computed exactly like
the existing ranking, and plain-language recommendations.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd

import build_ranking as br
from cooling_model import CoolingAssumptions, site_wue

# --------------------------------------------------------------------------
# Options the user can choose
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class CoolingOption:
    label: str
    water_factor: float     # share of an evaporative tower's water this option uses
    extra_pue: float        # extra PUE versus a water-cooled chiller plant
    note: str


COOLING_OPTIONS = {
    "evaporative": CoolingOption(
        "Evaporative cooling tower (water-cooled)", 1.00, 0.00,
        "The most common choice in India. Lowest electricity, highest water use."),
    "hybrid": CoolingOption(
        "Hybrid / adiabatic (water only on hot days)", 0.30, 0.06,
        "Dry coolers most of the year, sprays water only in hot months. "
        "Vendors report 50-80% water savings; 70% is assumed here."),
    "air": CoolingOption(
        "Air-cooled chillers / closed-loop dry coolers", 0.02, 0.15,
        "Almost no water on site (only small top-ups), but uses more electricity, "
        "especially in hot weather."),
}


@dataclass(frozen=True)
class WaterSource:
    label: str
    groundwater_share: float   # share of the draw that ends up as local groundwater pressure
    note: str


WATER_SOURCES = {
    "groundwater": WaterSource(
        "Borewell / groundwater", 1.00,
        "Every litre comes straight out of the district's aquifer."),
    "municipal": WaterSource(
        "Municipal or tanker supply", 0.50,
        "Partly from reservoirs, partly groundwater. Half is counted as groundwater pressure."),
    "recycled": WaterSource(
        "Treated sewage / recycled water", 0.00,
        "Does not take fresh groundwater. Needs a sewage treatment plant or a supply contract."),
}

LITRES_PER_PERSON_PER_DAY = 135     # CPHEEO urban water supply norm
GRID_KG_CO2_PER_KWH = 0.71          # CEA India grid emission factor (approx.)
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------
# Data loading (cached: runs once per app session)
# --------------------------------------------------------------------------


@lru_cache(maxsize=1)
def load_all():
    """Run the existing pipeline once and keep everything the app needs."""
    ranking, district, monthly = br.build()
    gw = br.load_groundwater().set_index("key")

    climatology = pd.read_csv(br.DATA / "weather_dc_monthly_climatology.csv")
    district = district.copy()
    district["gw_key"] = [br.gw_key(s, d) for s, d in zip(district["state"], district["district"])]

    ranking = ranking.copy()
    ranking["gw_key"] = [br.gw_key(s, d) for s, d in zip(ranking["state"], ranking["district"])]
    # Existing data-centre water per groundwater district (ham per year)
    cluster_ham = (ranking.groupby("gw_key")["water_ml_per_year"].sum() / 10.0).to_dict()
    return ranking, district, monthly, gw, climatology, cluster_ham


def districts():
    """List of (state, district) pairs the app can assess, sorted."""
    _, district, *_ = load_all()
    return sorted(zip(district["state"], district["district"]))


# --------------------------------------------------------------------------
# Assessment of a proposed data centre
# --------------------------------------------------------------------------


def _monthly_wue(state: str, district: str, cycles: float) -> pd.DataFrame:
    *_, climatology, _ = load_all()
    w = climatology[(climatology["state"] == state) & (climatology["district"] == district)].copy()
    w = w.sort_values("month").reset_index(drop=True)
    r = site_wue(w["t2m"].values, w["rh"].values, w["wetbulb"].values,
                 CoolingAssumptions(cycles_of_concentration=cycles))
    w["wue_tower"] = r["wue_l_per_kwh"]
    w["pue_tower"] = r["pue"]
    w["days"] = br.DAYS_IN_MONTH[w["month"].values - 1]
    return w


def assess(state: str, district: str, it_mw: float, load_factor: float = br.LOAD_FACTOR,
           cooling: str = "evaporative", source: str = "groundwater", cycles: float = 4.0,
           include_existing: bool = True) -> dict:
    """Assess one proposed data centre. Returns a dict of results."""
    ranking, dtable, _, gw, _, cluster_ham = load_all()
    opt = COOLING_OPTIONS[cooling]
    src = WATER_SOURCES[source]

    m = _monthly_wue(state, district, cycles)
    it_kwh_month = it_mw * 1000 * load_factor * 24 * m["days"]
    m["wue"] = m["wue_tower"] * opt.water_factor
    m["pue"] = m["pue_tower"] + opt.extra_pue
    m["water_ml"] = it_kwh_month * m["wue"] / 1e6           # litres -> megalitres
    m["month_name"] = [MONTH_NAMES[i - 1] for i in m["month"]]

    it_kwh_year = float(it_kwh_month.sum())
    water_ml = float(m["water_ml"].sum())
    wue_annual = water_ml * 1e6 / it_kwh_year
    pue_annual = float(np.average(m["pue"], weights=m["days"]))
    facility_kwh = it_kwh_year * pue_annual

    # Groundwater status of the district
    key = br.gw_key(state, district)
    g = gw.loc[key] if key in gw.index else None
    stage = float(g["stage_of_extraction_pct"]) if g is not None else np.nan
    category = g["category"] if g is not None else "No data"
    extractable_ham = float(g["extractable_resource_ham"]) if g is not None else np.nan
    cgwb_name = g["district"] if g is not None else "n/a"

    # Pressure on groundwater: existing data centres + this one
    new_gw_ham = water_ml / 10.0 * src.groundwater_share
    existing_ham = cluster_ham.get(key, 0.0) if include_existing else 0.0
    share_new_pct = 100 * new_gw_ham / extractable_ham if extractable_ham else np.nan
    share_cluster_pct = 100 * (existing_ham + new_gw_ham) / extractable_ham if extractable_ham else np.nan

    # Risk index, same weights and scaling as the published ranking
    s_gw = float(np.clip(stage / 150.0, 0, 1))
    s_climate = float(np.clip((wue_annual - 1.5) / (2.5 - 1.5), 0, 1))
    s_cluster = float(np.clip(share_cluster_pct / 2.0, 0, 1))
    risk = 100 * (br.W_GROUNDWATER * s_gw + br.W_CLIMATE * s_climate + br.W_CLUSTER * s_cluster)

    existing = ranking[(ranking["state"] == state) & (ranking["district"] == district)]

    return {
        "state": state, "district": district, "cgwb_district": cgwb_name,
        "it_mw": it_mw, "load_factor": load_factor, "cooling": cooling, "source": source,
        "cycles": cycles,
        "monthly": m,
        "it_kwh_year": it_kwh_year,
        "water_ml_year": water_ml,
        "water_litres_day": water_ml * 1e6 / 365,
        "people_equivalent": water_ml * 1e6 / 365 / LITRES_PER_PERSON_PER_DAY,
        "wue_annual": wue_annual,
        "peak_month": m.loc[m["wue"].idxmax(), "month_name"],
        "peak_wue": float(m["wue"].max()),
        "pue_annual": pue_annual,
        "facility_mwh_year": facility_kwh / 1000,
        "co2_tonnes_year": facility_kwh * GRID_KG_CO2_PER_KWH / 1000,
        "stage_pct": stage, "category": category, "extractable_ham": extractable_ham,
        "gw_stand_in": (state, district) in br.GROUNDWATER_STAND_IN,
        "new_share_pct": share_new_pct,
        "cluster_share_pct": share_cluster_pct,
        "existing_dcs": len(existing),
        "existing_mw": float(existing["it_mw_used"].sum()),
        "scores": {"Groundwater stress": s_gw, "Climate water intensity": s_climate,
                   "Cluster pressure": s_cluster},
        "risk_index": risk,
        "risk_tier": br.tier(risk),
    }


def compare_cooling(state, district, it_mw, load_factor, source, cycles) -> pd.DataFrame:
    """Same site, every cooling option side by side."""
    rows = []
    for k, opt in COOLING_OPTIONS.items():
        r = assess(state, district, it_mw, load_factor, k, source, cycles)
        rows.append({
            "Cooling": opt.label,
            "Water (million litres/yr)": r["water_ml_year"],
            "WUE (L/kWh)": r["wue_annual"],
            "PUE": r["pue_annual"],
            "Electricity (MWh/yr)": r["facility_mwh_year"],
            "CO2 (tonnes/yr)": r["co2_tonnes_year"],
            "Risk index": r["risk_index"],
            "key": k,
        })
    return pd.DataFrame(rows)


def compare_locations(it_mw, load_factor, cooling, source, cycles, states=None) -> pd.DataFrame:
    """Same data centre, every district. Lowest risk first."""
    rows = []
    for s, d in districts():
        if states and s not in states:
            continue
        r = assess(s, d, it_mw, load_factor, cooling, source, cycles)
        rows.append({
            "State": s, "District": d,
            "Risk index": r["risk_index"], "Risk tier": r["risk_tier"],
            "Groundwater used (%)": r["stage_pct"], "CGWB category": r["category"],
            "WUE (L/kWh)": r["wue_annual"],
            "Water (million litres/yr)": r["water_ml_year"],
            "Existing data centres": r["existing_dcs"],
            "DC share of groundwater (%)": r["cluster_share_pct"],
        })
    return pd.DataFrame(rows).sort_values("Risk index").reset_index(drop=True)


# --------------------------------------------------------------------------
# Recommendations
# --------------------------------------------------------------------------


def recommendations(r: dict) -> list[tuple[str, str]]:
    """Return a list of (level, text). level is 'error', 'warning', 'info' or 'success'."""
    out: list[tuple[str, str]] = []
    stage, cat = r["stage_pct"], r["category"]

    if stage >= 100:
        out.append(("error",
            f"**{r['district']} is over-exploited** ({stage:.0f}% of its groundwater is already used "
            "each year, more than is recharged). Do not use borewell water here."))
    elif stage >= 70:
        out.append(("warning",
            f"**{r['district']} is under pressure** ({stage:.0f}% of groundwater used, CGWB: {cat}). "
            "Avoid adding new groundwater demand."))
    else:
        out.append(("success",
            f"**{r['district']} groundwater is rated {cat}** ({stage:.0f}% used). "
            "There is headroom, but check the local block, which can be worse than the district average."))

    if r["cooling"] == "evaporative" and r["risk_index"] >= 50:
        alt = assess(r["state"], r["district"], r["it_mw"], r["load_factor"], "hybrid", r["source"], r["cycles"])
        saved = r["water_ml_year"] - alt["water_ml_year"]
        out.append(("warning",
            f"**Switch to hybrid / adiabatic cooling.** It would save about **{saved:,.0f} million litres a year** "
            f"and cut the risk index from {r['risk_index']:.0f} to {alt['risk_index']:.0f}, for about "
            f"{alt['facility_mwh_year'] - r['facility_mwh_year']:,.0f} MWh more electricity."))

    if r["source"] == "groundwater" and r["water_ml_year"] > 1:
        alt = assess(r["state"], r["district"], r["it_mw"], r["load_factor"], r["cooling"], "recycled", r["cycles"])
        change = (f" and the risk index falls from {r['risk_index']:.0f} to {alt['risk_index']:.0f}"
                  if r["risk_index"] - alt["risk_index"] >= 0.5 else "")
        out.append(("info",
            f"**Use treated sewage water** instead of borewells. That keeps about "
            f"{r['water_ml_year']:,.0f} million litres a year out of the aquifer "
            f"({r['new_share_pct']:.2f}% of the district's extractable groundwater){change}. "
            "Some Chennai and Bengaluru data centres already do this."))

    if r["cooling"] != "air" and r["cycles"] < 6:
        alt = assess(r["state"], r["district"], r["it_mw"], r["load_factor"], r["cooling"], r["source"], 6.0)
        pct = 100 * (1 - alt["water_ml_year"] / r["water_ml_year"])
        out.append(("info",
            f"**Reuse cooling water more** (raise cycles of concentration from {r['cycles']:.0f} to 6 with "
            f"better water treatment). That alone saves about {pct:.0f}% of the water."))

    if r["cooling"] != "air" and r["peak_wue"] > 1.15 * r["wue_annual"]:
        out.append(("info",
            f"**Plan for {r['peak_month']}.** That is the thirstiest month "
            f"({r['peak_wue']:.2f} L/kWh against {r['wue_annual']:.2f} on average). "
            "Make sure water storage covers it."))

    if r["cluster_share_pct"] >= 2:
        out.append(("warning",
            f"**Crowded cluster.** Data centres here (including this one) would use "
            f"{r['cluster_share_pct']:.1f}% of the district's extractable groundwater. "
            "Anything above 2% is scored as maximum cluster pressure."))

    if r["risk_index"] >= 50:
        better = compare_locations(r["it_mw"], r["load_factor"], r["cooling"], r["source"], r["cycles"])
        better = better[better["Risk index"] < 30].head(3)
        if len(better):
            names = ", ".join(f"{d} ({s}, {x:.0f})" for s, d, x in
                              zip(better["State"], better["District"], better["Risk index"]))
            out.append(("info", f"**Lower-risk locations** for the same data centre: {names}. "
                                "See the *Find the best location* page."))

    if r["gw_stand_in"]:
        out.append(("info", "CGWB has no groundwater figure for Kolkata, so North 24 Parganas is used instead."))
    return out
