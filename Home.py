"""Water Risk Checker for Indian data centres.

Run with:   streamlit run Home.py
"""

import plotly.express as px
import streamlit as st

from app_common import TIER_COLOURS, TIER_ORDER, load

st.set_page_config(page_title="Water Risk Checker", page_icon="💧", layout="wide")

ranking, district, _ = load()

st.title("💧 Water Risk Checker for Indian Data Centres")
st.markdown(
    "Data centres cool their servers with water. In India most use **evaporative cooling towers**, "
    "which evaporate about **2 litres of water for every kWh** the servers use. Many of them are being "
    "built in districts where groundwater is already over-used.\n\n"
    "This tool helps **planners, companies and regulators** answer three questions:"
)
c1, c2, c3 = st.columns(3)
c1.info("**1. How much water will a new data centre use here?**\n\nGo to *Check a new data centre*.")
c2.info("**2. Where should it be built to use less groundwater?**\n\nGo to *Find the best location*.")
c3.info("**3. Which existing data centres are most at risk?**\n\nGo to *Risk map* or *Ranking table*.")

st.subheader("India today, at a glance")
over = ranking["category"].eq("Over-Exploited")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Data centres tracked", f"{len(ranking)}")
k2.metric("Districts covered", f"{len(district)}")
k3.metric("In over-exploited districts", f"{over.sum()} ({100 * over.mean():.0f}%)",
          help="CGWB rates a district over-exploited when it pumps more groundwater than is recharged.")
k4.metric("Water per year (if tower-cooled)", f"{ranking['water_ml_per_year'].sum() / 1000:,.0f} bn L",
          help="Billion litres a year, if every data centre used evaporative cooling towers.")

top = district.sort_values("water_risk_index", ascending=True).tail(15)
fig = px.bar(top, x="water_risk_index", y="district", orientation="h", color="risk_tier",
             color_discrete_map=TIER_COLOURS, category_orders={"risk_tier": TIER_ORDER},
             hover_data={"state": True, "data_centres": True, "stage_of_extraction_pct": ":.0f"},
             labels={"water_risk_index": "Water risk index (0-100)", "district": "",
                     "risk_tier": "Risk", "stage_of_extraction_pct": "Groundwater used (%)",
                     "data_centres": "Data centres"},
             title="15 highest-risk data-centre districts")
fig.update_yaxes(categoryorder="total ascending")
fig.update_layout(height=480, margin=dict(l=10, r=10, t=50, b=10))
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Data: Central Ground Water Board, Dynamic Ground Water Resources of India 2024 (715 districts); "
    "NASA POWER weather 2015-2024; data-centre list from operator websites, PeeringDB and Data Center Map. "
    "See *How it works* for the method and limits."
)
