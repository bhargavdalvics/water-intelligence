import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app_common import TIER_COLOURS, engine, fmt_litres, load, site_inputs

st.set_page_config(page_title="Check a new data centre", page_icon="🏭", layout="wide")
load()

st.title("🏭 Check a new data centre")
st.write("Describe the data centre you want to build. The results update as you change anything.")

with st.sidebar:
    st.header("Your data centre")
    x = site_inputs("check")

state, district = x["place"]
r = engine.assess(state, district, x["it_mw"], x["load"], x["cooling"], x["source"], x["cycles"])

# ---- Headline -------------------------------------------------------------
colour = TIER_COLOURS[r["risk_tier"]]
st.markdown(
    f"<div style='padding:14px 18px;border-radius:10px;border-left:8px solid {colour};"
    f"background:rgba(127,127,127,0.08)'>"
    f"<span style='font-size:1.1rem'>{x['it_mw']:.0f} MW data centre in <b>{district}, {state}</b></span><br>"
    f"<span style='font-size:2rem;font-weight:700;color:{colour}'>Water risk: {r['risk_tier']} "
    f"({r['risk_index']:.0f} / 100)</span></div>",
    unsafe_allow_html=True,
)
st.write("")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Water use per year", fmt_litres(r["water_ml_year"]))
m2.metric("Per day", f"{r['water_litres_day'] / 1e6:,.2f} million L",
          help="About the same as the daily water of the number of people shown below.")
m3.metric("Same as daily water for", f"{r['people_equivalent']:,.0f} people",
          help=f"At {engine.LITRES_PER_PERSON_PER_DAY} litres per person per day (CPHEEO norm).")
m4.metric("Water per kWh (WUE)", f"{r['wue_annual']:.2f} L/kWh")

m5, m6, m7, m8 = st.columns(4)
stage_txt = f"{r['stage_pct']:.0f}%" if r["stage_pct"] == r["stage_pct"] else "n/a"
m5.metric("District groundwater used", stage_txt,
          help="CGWB stage of extraction: groundwater pumped each year divided by what can safely be pumped. "
               "Above 100% means the water table is falling.")
m6.metric("CGWB category", r["category"])
m7.metric("Energy efficiency (PUE)", f"{r['pue_annual']:.2f}",
          help="Total electricity divided by server electricity. Lower is better. 1.0 would be perfect.")
m8.metric("CO₂ per year", f"{r['co2_tonnes_year'] / 1000:,.0f}k tonnes",
          help="From the electricity used, at India's grid average of 0.71 kg CO₂ per kWh.")

# ---- Recommendations ----------------------------------------------------
st.subheader("What should you do?")
for level, text in engine.recommendations(r):
    getattr(st, level)(text)

# ---- Charts -------------------------------------------------------------
left, right = st.columns(2)
with left:
    m = r["monthly"]
    fig = go.Figure()
    fig.add_bar(x=m["month_name"], y=m["water_ml"], name="Water (million L)", marker_color="#1f6fb2")
    fig.add_scatter(x=m["month_name"], y=m["wetbulb"], name="Wet-bulb temp (°C)", yaxis="y2",
                    mode="lines+markers", line=dict(color="#ef6548"))
    fig.update_layout(title="Water use month by month", height=380,
                      yaxis=dict(title="Million litres"),
                      yaxis2=dict(title="Wet-bulb °C", overlaying="y", side="right", showgrid=False),
                      legend=dict(orientation="h", y=-0.2), margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)
with right:
    sc = r["scores"]
    weights = {"Groundwater stress": 55, "Climate water intensity": 20, "Cluster pressure": 25}
    parts = [{"Part": k, "Points": v * weights[k], "Max": weights[k]} for k, v in sc.items()]
    fig = px.bar(parts, x="Points", y="Part", orientation="h", text_auto=".0f",
                 range_x=[0, 55], title="Where the risk score comes from")
    fig.add_scatter(x=[p["Max"] for p in parts], y=[p["Part"] for p in parts], mode="markers",
                    marker=dict(symbol="line-ns-open", size=22, color="#888"), name="Maximum")
    fig.update_layout(height=380, showlegend=False, yaxis_title="", margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        f"Groundwater stress: how much of {district}'s groundwater is already used. "
        "Climate water intensity: how much water each kWh needs with your cooling type in this weather. "
        f"Cluster pressure: water of all data centres here ({r['existing_dcs']} existing + yours) "
        f"as a share of the district's groundwater, now {r['cluster_share_pct']:.2f}%."
    )

# ---- Cooling comparison -------------------------------------------------
st.subheader("Compare cooling types for this site")
cmp = engine.compare_cooling(state, district, x["it_mw"], x["load"], x["source"], x["cycles"])
show = cmp.drop(columns="key").copy()
st.dataframe(
    show.style.format({
        "Water (million litres/yr)": "{:,.0f}", "WUE (L/kWh)": "{:.2f}", "PUE": "{:.2f}",
        "Electricity (MWh/yr)": "{:,.0f}", "CO2 (tonnes/yr)": "{:,.0f}", "Risk index": "{:.0f}",
    }),
    hide_index=True, use_container_width=True,
)
st.caption("The trade-off: less water usually means more electricity, and so more CO₂ on India's coal-heavy grid.")

if r["gw_stand_in"] or r["cgwb_district"] != district:
    st.caption(f"Groundwater figures use the CGWB district **{r['cgwb_district']}**.")
