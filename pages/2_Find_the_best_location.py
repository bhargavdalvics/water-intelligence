import plotly.express as px
import streamlit as st

from app_common import TIER_COLOURS, TIER_ORDER, engine, load, site_inputs

st.set_page_config(page_title="Find the best location", page_icon="📍", layout="wide")
load()

st.title("📍 Find the best location")
st.write("Same data centre, every district. The app checks all 30 locations and puts the lowest risk first.")

with st.sidebar:
    st.header("Your data centre")
    x = site_inputs("best", with_district=False)
    states = sorted({s for s, _ in engine.districts()})
    chosen = st.multiselect("Only these states (optional)", states)

df = engine.compare_locations(x["it_mw"], x["load"], x["cooling"], x["source"], x["cycles"], chosen or None)

best = df.iloc[0]
worst = df.iloc[-1]
c1, c2, c3 = st.columns(3)
c1.success(f"**Best:** {best['District']}, {best['State']}\n\nRisk {best['Risk index']:.0f} ({best['Risk tier']})")
c2.error(f"**Worst:** {worst['District']}, {worst['State']}\n\nRisk {worst['Risk index']:.0f} ({worst['Risk tier']})")
c3.info(f"**Water use ranges** from {df['Water (million litres/yr)'].min():,.0f} to "
        f"{df['Water (million litres/yr)'].max():,.0f} million litres a year, depending on the climate.")

fig = px.bar(df.sort_values("Risk index", ascending=False), x="Risk index", y="District", orientation="h",
             color="Risk tier", color_discrete_map=TIER_COLOURS, category_orders={"Risk tier": TIER_ORDER},
             hover_data=["State", "CGWB category", "Groundwater used (%)", "WUE (L/kWh)"],
             title="Water risk index if built in each district (lower is better)")
fig.update_yaxes(categoryorder="total descending")
fig.update_layout(height=max(400, 24 * len(df)), yaxis_title="", margin=dict(l=10, r=10, t=50, b=10))
st.plotly_chart(fig, use_container_width=True)

st.subheader("Full comparison")
st.dataframe(
    df.style.format({
        "Risk index": "{:.0f}", "Groundwater used (%)": "{:.0f}", "WUE (L/kWh)": "{:.2f}",
        "Water (million litres/yr)": "{:,.0f}", "DC share of groundwater (%)": "{:.2f}",
    }),
    hide_index=True, use_container_width=True,
)
st.download_button("Download this table (CSV)", df.to_csv(index=False), "best_locations.csv", "text/csv")
st.caption("A low score does not mean water is unlimited. Also check land, power supply, fibre and the local "
           "groundwater block before deciding.")
