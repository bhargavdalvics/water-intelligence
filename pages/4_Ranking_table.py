import streamlit as st

from app_common import TIER_ORDER, load

st.set_page_config(page_title="Ranking table", page_icon="📊", layout="wide")
ranking, district, _ = load()

st.title("📊 Ranking table")

tab1, tab2 = st.tabs(["By data centre", "By district"])

with tab1:
    c1, c2, c3 = st.columns(3)
    states = c1.multiselect("State", sorted(ranking["state"].unique()))
    tiers = c2.multiselect("Risk level", TIER_ORDER)
    search = c3.text_input("Search name or operator")
    df = ranking
    if states:
        df = df[df["state"].isin(states)]
    if tiers:
        df = df[df["risk_tier"].isin(tiers)]
    if search:
        s = search.lower()
        df = df[df["name"].str.lower().str.contains(s, regex=False)
                | df["operator"].str.lower().str.contains(s, regex=False)]
    cols = {
        "rank": "Rank", "name": "Data centre", "operator": "Operator", "city": "City",
        "district": "District", "state": "State", "status": "Status", "it_mw_used": "IT MW",
        "wue_annual": "WUE (L/kWh)", "water_ml_per_year": "Water (million L/yr)",
        "stage_of_extraction_pct": "Groundwater used (%)", "category": "CGWB category",
        "water_risk_index": "Risk index", "risk_tier": "Risk",
    }
    view = df[list(cols)].rename(columns=cols)
    st.caption(f"{len(view)} data centres")
    st.dataframe(view, hide_index=True, use_container_width=True, height=560,
                 column_config={"Rank": st.column_config.NumberColumn(format="%d"),
                                "Risk index": st.column_config.ProgressColumn(min_value=0, max_value=100,
                                                                              format="%.0f")})
    st.download_button("Download (CSV)", df.to_csv(index=False), "dc_water_risk_ranking.csv", "text/csv")

with tab2:
    dcols = {
        "district": "District", "state": "State", "data_centres": "Data centres", "it_mw_used": "IT MW",
        "water_ml_per_year": "Water (million L/yr)", "wue_annual": "WUE (L/kWh)",
        "stage_of_extraction_pct": "Groundwater used (%)", "category": "CGWB category",
        "cluster_share_of_resource_pct": "DC share of groundwater (%)",
        "water_risk_index": "Risk index", "risk_tier": "Risk",
    }
    dview = district[list(dcols)].rename(columns=dcols)
    st.dataframe(dview, hide_index=True, use_container_width=True, height=560,
                 column_config={"Risk index": st.column_config.ProgressColumn(min_value=0, max_value=100,
                                                                              format="%.0f")})
    st.download_button("Download (CSV)", district.to_csv(index=False), "district_water_risk.csv", "text/csv")
