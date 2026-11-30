import plotly.express as px
import streamlit as st

from app_common import TIER_COLOURS, TIER_ORDER, load

st.set_page_config(page_title="Risk map", page_icon="🗺️", layout="wide")
ranking, _, _ = load()

st.title("🗺️ Risk map of existing data centres")
st.write("Each dot is a data centre. Colour shows water risk, size shows capacity. Hover over a dot for details.")

with st.sidebar:
    st.header("Filters")
    tiers = st.multiselect("Risk level", TIER_ORDER, default=TIER_ORDER)
    states = st.multiselect("State", sorted(ranking["state"].unique()))
    operational_only = st.checkbox("Only operational data centres", False)

df = ranking[ranking["risk_tier"].isin(tiers)]
if states:
    df = df[df["state"].isin(states)]
if operational_only:
    df = df[df["status"].str.startswith("Operational")]

st.caption(f"Showing {len(df)} of {len(ranking)} data centres.")
if df.empty:
    st.warning("Nothing matches these filters.")
    st.stop()

fig = px.scatter_map(
    df, lat="latitude", lon="longitude", color="risk_tier", size="it_mw_used", size_max=28,
    color_discrete_map=TIER_COLOURS, category_orders={"risk_tier": TIER_ORDER},
    hover_name="name",
    hover_data={"operator": True, "city": True, "status": True, "it_mw_used": ":.0f",
                "water_ml_per_year": ":,.0f", "category": True, "water_risk_index": ":.0f",
                "latitude": False, "longitude": False, "risk_tier": False},
    labels={"risk_tier": "Risk", "it_mw_used": "IT MW", "water_ml_per_year": "Water (million L/yr)",
            "category": "Groundwater", "water_risk_index": "Risk index", "operator": "Operator",
            "city": "City", "status": "Status"},
    zoom=3.8, center={"lat": 22.5, "lon": 79.0}, map_style="open-street-map",
)
fig.update_layout(height=680, margin=dict(l=0, r=0, t=0, b=0), legend=dict(y=0.98, x=0.01))
st.plotly_chart(fig, use_container_width=True)
st.caption("Where a data centre's exact address is not public, it is placed at its district centre.")
