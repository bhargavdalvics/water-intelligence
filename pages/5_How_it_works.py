import streamlit as st

from app_common import engine

st.set_page_config(page_title="How it works", page_icon="ℹ️", layout="wide")

st.title("ℹ️ How it works")

st.markdown("""
### The problem
Servers turn electricity into heat. Most Indian data centres remove that heat with **evaporative
cooling towers**: warm water is sprayed into moving air, some of it evaporates, and the rest comes
back cooler. The evaporated water is gone for good. Many new data centres are being built in
districts (Chennai, Noida, Bengaluru, Gurugram) where groundwater is already pumped faster than
rain refills it.

### Step 1: How much water per kWh? (the cooling model)
For every district and month we take 10 years of NASA POWER weather (temperature, humidity,
wet-bulb temperature) and calculate:

1. **Heat to remove** = server power + the chiller's own power. Chillers work harder when the
   wet-bulb temperature is high.
2. **Share of heat removed by evaporation**, from an energy balance of the air going through the
   tower. Hot, dry air evaporates more water than humid air.
3. **Evaporation** = that heat ÷ the energy needed to evaporate 1 litre.
4. **Blowdown** = water drained to stop minerals building up = evaporation ÷ (cycles − 1).

The result is **WUE** (water usage effectiveness) in litres per kWh, usually 1.8 to 2.7 for a tower.

### Step 2: How stressed is the groundwater?
From the Central Ground Water Board's 2024 assessment we use the **stage of extraction**:
groundwater pumped each year ÷ groundwater that can be pumped safely. Above 100% the district is
*Over-Exploited*.

### Step 3: Water risk index (0 to 100)
| Part | Weight | What it measures |
|---|---|---|
| Groundwater stress | 55% | stage of extraction ÷ 150%, capped at 1 |
| Climate water intensity | 20% | (WUE − 1.5) ÷ 1.0, between 0 and 1 |
| Cluster pressure | 25% | water of all data centres in the district ÷ district groundwater; 2% or more = full score |

**Very high** ≥ 70, **High** 50-70, **Medium** 30-50, **Low** < 30.
""")

st.markdown("### Cooling types used in the app")
st.table([{"Cooling type": o.label, "Water vs a tower": f"{o.water_factor:.0%}",
           "Extra PUE": f"+{o.extra_pue:.2f}", "Notes": o.note} for o in engine.COOLING_OPTIONS.values()])
st.markdown("### Water sources")
st.table([{"Source": s.label, "Counted as groundwater": f"{s.groundwater_share:.0%}", "Notes": s.note}
          for s in engine.WATER_SOURCES.values()])

st.markdown("""
### Limits you should know
* Hybrid and air-cooled figures are typical values, not a detailed design.
* 75 existing data centres have no published capacity and are assumed to be 10 MW.
* District groundwater is not the same as a site's actual water supply. A "Safe" district can contain
  over-exploited blocks.
* NASA POWER weather is about 50 km resolution, so nearby districts can share a grid cell.
* Only the 30 districts that have data centres today can be checked. More can be added by running
  `scripts/fetch_power_climatology.py` with new points.

### Data sources
* CGWB, *Dynamic Ground Water Resources of India 2024*
* NASA POWER daily weather, 2015-2024 (power.larc.nasa.gov)
* Data-centre list: operator websites, PeeringDB, Data Center Map
""")
