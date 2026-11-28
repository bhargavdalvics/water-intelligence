"""Charts (PNG, for the README) and the interactive map (HTML)."""

from __future__ import annotations

import html

import folium
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import build_ranking as br

FIG = br.OUT / "figures"

# Palette (validated reference palette, light mode)
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
TIER_COLOURS = {"Low": "#84b9f3", "Medium": "#338ced", "High": "#1b64be", "Very high": "#0e3d7e"}
TIER_ORDER = ["Very high", "High", "Medium", "Low"]
MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2,
    "ytick.color": TEXT2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "figure.dpi": 150,
})


def fig_district_index(district: pd.DataFrame, ranking: pd.DataFrame):
    comp = (ranking.groupby(["state", "district"])[["score_groundwater", "score_climate", "score_cluster"]]
            .first().reset_index())
    d = district.merge(comp, on=["state", "district"]).sort_values("water_risk_index")
    parts = [
        ("Groundwater stress", 100 * br.W_GROUNDWATER * d["score_groundwater"]),
        ("Climate (cooling water per kWh)", 100 * br.W_CLIMATE * d["score_climate"]),
        ("Data-centre cluster pressure", 100 * br.W_CLUSTER * d["score_cluster"]),
    ]
    fig, ax = plt.subplots(figsize=(8.5, 9))
    y = np.arange(len(d))
    left = np.zeros(len(d))
    for (label, vals), c in zip(parts, SERIES):
        ax.barh(y, vals, left=left, height=0.7, color=c, edgecolor="white", linewidth=1.5, label=label)
        left += vals.values
    for yi, v, n in zip(y, d["water_risk_index"], d["data_centres"]):
        ax.text(v + 0.8, yi, f"{v:.0f}", va="center", fontsize=8.5, color=TEXT)
    ax.set_yticks(y, [f"{dist} ({n})" for dist, n in zip(d["district"], d["data_centres"])], fontsize=8.5)
    ax.set_xlim(0, 100)
    ax.grid(axis="y", visible=False)
    for x, lab in [(30, "Medium"), (50, "High"), (70, "Very high")]:
        ax.axvline(x, color=TEXT2, linewidth=0.8, linestyle=(0, (2, 3)))
        ax.text(x + 0.5, len(d) - 0.3, lab, fontsize=8, color=TEXT2, va="bottom")
    ax.set_xlabel("Water risk index (0-100)")
    ax.set_title("Water risk index by district (number of data centres)", loc="left", color=TEXT, fontsize=12)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG / "district_risk_index.png")
    plt.close(fig)


def fig_monthly_wue(monthly: pd.DataFrame):
    hubs = [("Chennai", "Chennai"), ("Gautam Buddha Nagar", "Noida"), ("Ranga Reddy", "Hyderabad"),
            ("Mumbai Suburban", "Mumbai"), ("Bengaluru Urban", "Bengaluru")]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    for (dist, label), c in zip(hubs, SERIES):
        m = monthly[monthly["district"] == dist].sort_values("month")
        ax.plot(m["month"], m["wue_l_per_kwh"], color=c, linewidth=2, marker="o", markersize=4, label=label)
    ax.set_xticks(range(1, 13), MONTHS)
    ax.set_xlim(0.7, 12.3)
    ax.set_ylabel("Water use, litres per kWh of IT load")
    ax.set_title("Modelled cooling-tower water use through the year", loc="left", color=TEXT, fontsize=12)
    ax.legend(frameon=False, fontsize=8.5, ncol=5, loc="upper left", bbox_to_anchor=(0, -0.1))
    fig.tight_layout()
    fig.savefig(FIG / "monthly_wue_hubs.png")
    plt.close(fig)


def fig_stress_vs_demand(district: pd.DataFrame):
    d = district.dropna(subset=["stage_of_extraction_pct"])
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.axvspan(100, 240, color="#f4f4f4", zorder=0)
    ax.axvline(100, color=TEXT2, linewidth=0.8, linestyle=(0, (2, 3)))
    ax.text(102, d["water_ml_per_year"].max() * 1.3, "Over-exploited\n(extraction > recharge)", fontsize=8, color=TEXT2, va="top")
    sizes = 30 + 12 * d["data_centres"]
    ax.scatter(d["stage_of_extraction_pct"], d["water_ml_per_year"], s=sizes, color=SERIES[0],
               edgecolor="white", linewidth=1.5, alpha=0.9, zorder=3)
    label_these = {"Chennai", "Gautam Buddha Nagar", "Ranga Reddy", "Thane", "Bengaluru Urban",
                   "Jaipur", "Gurugram", "Mumbai Suburban", "Pune", "Visakhapatnam", "Jamnagar"}
    short = {"Gautam Buddha Nagar": "Noida (GB Nagar)", "Ranga Reddy": "Hyderabad (Ranga Reddy)",
             "Thane": "Navi Mumbai (Thane)"}
    offsets = {"Chennai": (8, -12), "Gautam Buddha Nagar": (-10, 10), "Jamnagar": (0, -16),
               "Visakhapatnam": (8, 4), "Thane": (12, 2)}
    for _, r in d[d["district"].isin(label_these)].iterrows():
        dx, dy = offsets.get(r["district"], (7, 4))
        ax.annotate(short.get(r["district"], r["district"]), (r["stage_of_extraction_pct"], r["water_ml_per_year"]),
                    xytext=(dx, dy), textcoords="offset points", fontsize=8, color=TEXT,
                    ha="right" if dx < 0 else ("center" if dx == 0 else "left"))
    ax.set_yscale("log")
    ax.set_xlim(0, 240)
    ax.set_xlabel("Groundwater stage of extraction, % (CGWB 2024)")
    ax.set_ylabel("Estimated data-centre water use, ML/year (log)")
    ax.set_title("Where data-centre water demand meets groundwater stress", loc="left", color=TEXT, fontsize=12)
    ax.text(0, -0.13, "One circle per district; circle size = number of data centres. Water use assumes evaporative cooling at 70% load.",
            transform=ax.transAxes, fontsize=7.5, color=TEXT2)
    fig.tight_layout()
    fig.savefig(FIG / "stress_vs_demand.png")
    plt.close(fig)


def build_map(ranking: pd.DataFrame, district: pd.DataFrame):
    m = folium.Map(location=[21.5, 79.0], zoom_start=5, tiles="OpenStreetMap", control_scale=True)
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    groups = {t: folium.FeatureGroup(name=f"{t} risk", show=True) for t in TIER_ORDER}
    rng = np.random.default_rng(7)
    for _, r in ranking.iterrows():
        lat, lon = r["latitude"], r["longitude"]
        if str(r["coord_precision"]).startswith("District centroid"):
            lat += rng.normal(0, 0.03)
            lon += rng.normal(0, 0.03)
        radius = 4 + 2.2 * np.sqrt(r["it_mw_used"])
        e = html.escape
        popup = (
            f"<b>{e(str(r['name']))}</b><br>{e(str(r['operator']))}<br>"
            f"{e(str(r['city']))}, {e(str(r['district']))}, {e(str(r['state']))}<br>"
            f"<hr style='margin:4px 0'>"
            f"<b>Water risk index: {r['water_risk_index']:.0f}</b> ({e(r['risk_tier'])}), rank {int(r['rank'])} of {len(ranking)}<br>"
            f"Groundwater: {r['stage_of_extraction_pct']:.0f}% extracted ({e(str(r['category']))})<br>"
            f"Cooling water: {r['wue_annual']:.2f} L/kWh (peak {r['wue_peak_month']:.2f} in {month_names[int(r['peak_month']) - 1]})<br>"
            f"IT load used: {r['it_mw_used']:.0f} MW ({e(str(r['capacity_used_basis']))})<br>"
            f"Est. water if evaporatively cooled: {r['water_ml_per_year']:.0f} ML/yr"
        )
        folium.CircleMarker(
            location=[lat, lon], radius=float(radius),
            color="white", weight=1.5, fill=True, fill_color=TIER_COLOURS[r["risk_tier"]], fill_opacity=0.9,
            tooltip=f"{r['name']}: {r['water_risk_index']:.0f} ({r['risk_tier']})",
            popup=folium.Popup(popup, max_width=320),
        ).add_to(groups[r["risk_tier"]])
    for t in TIER_ORDER:
        groups[t].add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)

    legend = "".join(
        f"<div><span style='display:inline-block;width:12px;height:12px;border-radius:6px;"
        f"background:{TIER_COLOURS[t]};margin-right:6px;vertical-align:middle'></span>{t}</div>"
        for t in TIER_ORDER)
    m.get_root().html.add_child(folium.Element(
        "<div style='position:fixed;bottom:24px;left:12px;z-index:9999;background:white;padding:10px 12px;"
        "border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.2);font:12px/1.5 sans-serif;color:#191919;max-width:230px'>"
        "<b>Data-centre water risk</b><br>" + legend +
        "<div style='color:#666;margin-top:6px'>Circle size = IT load. Click a circle for details.</div></div>"))
    m.get_root().html.add_child(folium.Element(
        "<title>India data centre water risk</title>"))
    m.save(str(br.OUT / "water_risk_map.html"))


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    ranking = pd.read_csv(br.OUT / "dc_water_risk_ranking.csv")
    district = pd.read_csv(br.OUT / "district_water_risk.csv")
    monthly = pd.read_csv(br.OUT / "district_monthly_wue.csv")
    fig_district_index(district, ranking)
    fig_monthly_wue(monthly)
    fig_stress_vs_demand(district)
    build_map(ranking, district)
    print("figures and map written to", br.OUT)


if __name__ == "__main__":
    main()
