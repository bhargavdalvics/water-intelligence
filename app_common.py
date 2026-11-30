"""Shared helpers for the Streamlit pages: paths, cached data, colours."""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import water_engine as engine  # noqa: E402

TIER_COLOURS = {
    "Very high": "#b2182b",
    "High": "#ef6548",
    "Medium": "#f2b134",
    "Low": "#2c8c5a",
    "No data": "#9e9e9e",
}
TIER_ORDER = ["Very high", "High", "Medium", "Low"]


@st.cache_data(show_spinner="Loading data and running the model...")
def load():
    ranking, district, monthly, *_ = engine.load_all()
    return ranking, district, monthly


def district_label(pair):
    state, district = pair
    return f"{district} ({state})"


def site_inputs(prefix: str, with_district: bool = True):
    """The common input form. Returns a dict of the user's choices."""
    out = {}
    if with_district:
        options = engine.districts()
        default = options.index(("Tamil Nadu", "Chennai"))
        out["place"] = st.selectbox("Location (district)", options, index=default,
                                    format_func=district_label, key=f"{prefix}_place",
                                    help="The 30 districts where we have 10 years of NASA weather data.")
    out["it_mw"] = st.number_input("IT capacity (MW)", min_value=1.0, max_value=1000.0, value=50.0,
                                   step=5.0, key=f"{prefix}_mw",
                                   help="Power used by the servers. Small: under 10 MW. Hyperscale: 50 MW and up.")
    out["load"] = st.slider("Average load (%)", 30, 100, 70, 5, key=f"{prefix}_load",
                            help="Data centres rarely run at full capacity. 70% is typical.") / 100
    cool_keys = list(engine.COOLING_OPTIONS)
    out["cooling"] = st.radio("Cooling type", cool_keys, key=f"{prefix}_cool",
                              format_func=lambda k: engine.COOLING_OPTIONS[k].label)
    st.caption(engine.COOLING_OPTIONS[out["cooling"]].note)
    src_keys = list(engine.WATER_SOURCES)
    out["source"] = st.radio("Water source", src_keys, key=f"{prefix}_src",
                             format_func=lambda k: engine.WATER_SOURCES[k].label)
    st.caption(engine.WATER_SOURCES[out["source"]].note)
    out["cycles"] = float(st.slider("Cycles of concentration", 3, 10, 4, 1, key=f"{prefix}_cycles",
                                    help="How many times cooling water is reused before it is drained. "
                                         "Higher means less water wasted, but needs better water treatment. "
                                         "4 is typical in India."))
    return out


def fmt_litres(ml_per_year: float) -> str:
    """Megalitres per year as an easy-to-read string."""
    if ml_per_year >= 1000:
        return f"{ml_per_year / 1000:,.2f} billion L"
    return f"{ml_per_year:,.0f} million L"
