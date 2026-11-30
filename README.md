# Water Intelligence for Data Centres (India)

**Which Indian data centres face the highest water risk?** This project combines a physics-based cooling-water model, 10 years of NASA weather data, and the Central Ground Water Board's 2024 district assessment to score and rank **161 data centres in 30 districts**.

![Water risk index by district](outputs/figures/district_risk_index.png)

## The app: Water Risk Checker

The project includes a web app that turns the analysis into a decision tool. Anyone can describe a planned data centre and see its water footprint and risk before it is built.

| Page | What it does |
|---|---|
| **Check a new data centre** | Choose a district, IT capacity (MW), load, cooling type, water source and cycles of concentration. Get annual and monthly water use, litres per kWh, people-equivalent, PUE, CO2, the district's groundwater status, a 0-100 water risk score with its breakdown, a side-by-side comparison of cooling types, and recommendations. |
| **Find the best location** | Runs the same data centre through all 30 districts and ranks them from lowest to highest risk. |
| **Risk map** | All 161 existing data centres on a map, coloured by risk and sized by capacity, with filters. |
| **Ranking table** | Searchable, filterable ranking by data centre and by district, with CSV download. |
| **How it works** | The method, assumptions and data sources in plain language. |

![Check a new data centre](docs/screenshots/check_site.png)

### Run it on your computer

You need Python 3.10 or newer.

```bash
# 1. get the code
git clone https://github.com/bhargavdalvics/water-intelligence.git
cd water-intelligence

# 2. install the libraries (once)
python3 -m pip install -r requirements.txt

# 3. start the app
python3 -m streamlit run Home.py
```

The app opens in your browser at http://localhost:8501. If the terminal asks for an email the first time, just press Enter. Press `Ctrl + C` in the terminal to stop it.

## Key findings

1. **Data centres cluster in places that are already short of groundwater.** 32% of the data centres (52 of 161) sit in a district CGWB rates *Over-Exploited*, meaning more groundwater is pumped each year than is recharged. Nationally, only 14% of districts carry that rating.
2. **Chennai ranks highest (index 81 out of 100).** Its groundwater extraction is at 125% of recharge. Its 15 data centres (about 500 MW) would need roughly **6 billion litres a year** if cooled by evaporative towers. That is about 6.5% of the district's annual extractable groundwater, or the daily needs of about 120,000 people.
3. **Noida (Gautam Buddha Nagar) is second.** It combines over-exploited groundwater (107%) with the thirstiest climate of the big hubs. Hot, dry pre-monsoon air pushes modelled cooling water to **2.6 L/kWh in April**, 30% above its monsoon low.
4. **"Safe" groundwater labels can hide real pressure.** Navi Mumbai (Thane district) is rated Safe at 19% extraction. Even so, its 1.7 GW pipeline of data centres would use water equal to **13% of the district's extractable groundwater**. Hyderabad's cluster in Ranga Reddy (Safe, 66%) adds 2.7%, while Hyderabad district next door is already over-exploited (103%).
5. **Climate matters less than groundwater, but it is not negligible.** Annual water use per kWh ranges from 1.95 L/kWh in humid coastal cities (Kolkata, Visakhapatnam, Chennai) to 2.29 L/kWh in hot, dry inland ones (Jaipur, Gandhinagar, Delhi NCR).
6. **The ranking holds up when the weights change.** Under four alternative weightings, the district ranking correlates 0.92 to 0.99 with the base case (Spearman). Chennai and Noida stay in the top five in 4 of 5 scenarios.

At stated capacities (5.8 GW, including planned sites) the 161 facilities would use about **73 billion litres a year** if evaporatively cooled. The 1.4 GW operational today accounts for about 18 billion litres.

| | |
|---|---|
| ![Monthly WUE](outputs/figures/monthly_wue_hubs.png) | ![Stress vs demand](outputs/figures/stress_vs_demand.png) |

**Interactive map:** open [`outputs/water_risk_map.html`](outputs/water_risk_map.html) in a browser. Every data centre is shown, coloured by risk tier and sized by IT load, and you can click one for its details.

## Method

### 1. Cooling water model (`src/cooling_model.py`)
The model estimates on-site water use effectiveness (WUE, litres per kWh of IT load) for an evaporative cooling tower, from monthly temperature, humidity and wet-bulb temperature:

1. **Heat to reject** is IT load × (1 + 1/COP). Chiller COP falls 0.15 per °C of wet-bulb above 20 °C, because condenser water can only be cooled to about 4 °C above wet-bulb.
2. **Latent fraction.** A psychrometric energy balance across the tower gives the share of that heat carried away by evaporation. Inlet air is at ambient conditions; outlet air is saturated at the mean condenser-water temperature. Hot, dry air gives a fraction above 1, because the air itself is cooled by evaporation.
3. **Evaporation** = latent heat ÷ latent heat of vaporisation. **Blowdown** = evaporation ÷ (cycles of concentration − 1), with a base case of 4 cycles.

### 2. Groundwater stress
The model uses the CGWB *Dynamic Ground Water Resources of India 2024* data for 715 districts. **Stage of extraction** = annual extraction ÷ extractable resource. Districts above 100% are over-exploited.

### 3. Water risk index (0 to 100), per data centre
| Component | Weight | Scaling |
|---|---|---|
| Groundwater stress | 55% | stage of extraction ÷ 150%, capped at 1 |
| Climate water intensity | 20% | (annual WUE − 1.5) ÷ (2.5 − 1.5) |
| Cluster pressure | 25% | water use of all data centres in the district ÷ the district's extractable groundwater, where 2% or more scores 1 |

Tiers: Very high ≥ 70, High 50 to 70, Medium 30 to 50, Low < 30. Data centres in the same district share an index, and ties are broken by estimated water volume.

### 4. Annual water volume
IT capacity × 70% load × 8,760 h × annual WUE. Where capacity is missing, the size-class median is used if a size class is known, otherwise 10 MW. Campus or programme totals above 300 MW are capped.

## Assumptions and limitations

* **The volumes assume evaporative cooling.** Air-cooled and hybrid sites use much less water on site, though more electricity.
* **75 data centres have no published capacity** and are assumed to be 10 MW. Three gigawatt-scale campus announcements are capped at 300 MW. Treat volumes as orders of magnitude.
* **District groundwater stress is not the same as water supply.** Urban data centres often buy municipal or tanker water, and Mumbai mostly runs on surface reservoirs. CGWB also assesses blocks, so a "Safe" district can contain over-exploited blocks.
* **NASA POWER is about 50 km reanalysis**, not station data. Mumbai, Thane and Raigad share one grid cell, as do Delhi and Noida, and Chennai, Chengalpattu and Kancheepuram. The Mumbai cell runs hotter and drier than the coast. POWER wet-bulb is a derived value.
* **Kolkata has no CGWB stage value**, so North 24 Parganas (New Town and Salt Lake) stands in for it. Eleven data centres with no stated district were assigned to their city's main data-centre district.

## Repository layout

```
data/
  raw/cgwb/          CGWB 2024 national compilation (PDF) and the extracted district table
  raw/nasa_power/    daily NASA POWER weather for Mumbai, Chennai, Hyderabad and Noida
  processed/
    india_data_centres.csv / .xlsx        161 data centres, from public sources (operator sites, PeeringDB, Data Center Map)
    groundwater_districts.csv             CGWB 2024 district assessment, 715 districts
    weather_dc_monthly_climatology.csv    NASA POWER 2015-2024 monthly means at 30 data-centre districts
    dc_locations.csv                      the 30 districts and the coordinates used for the weather
    weather_daily.csv, weather_annual_summary.csv, groundwater_target_districts.csv
scripts/             data download and cleaning (NASA POWER, CGWB)
Home.py              the web app's start page (streamlit run Home.py)
pages/               the app's other pages
app_common.py        shared code for the app pages
src/
  water_engine.py      assesses a proposed data centre, compares cooling types and locations, writes recommendations
  cooling_model.py     psychrometric cooling-tower water model
  build_ranking.py     joins the data, scores and ranks
  sensitivity.py       weight and assumption sensitivity
  make_figures.py      charts and interactive map
notebooks/water_risk_analysis.ipynb   end-to-end walkthrough, executed
outputs/             ranking CSVs, sensitivity tables, figures, map
docs/
  cooling_primer.md                 background: how data-centre cooling uses water (PUE, WUE, wet-bulb), 13 sources
  resume_and_talking_points.md
```

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt

# 1. (optional) re-download the data
.venv/bin/python scripts/fetch_cgwb_groundwater.py      # CGWB 2024 PDF -> district table
.venv/bin/python scripts/clean_cgwb_groundwater.py
.venv/bin/python scripts/fetch_nasa_power.py            # daily weather, 4 hub cities
.venv/bin/python scripts/fetch_power_climatology.py     # monthly climatology, 30 districts

# 2. the analysis
cd src
../.venv/bin/python build_ranking.py && ../.venv/bin/python sensitivity.py && ../.venv/bin/python make_figures.py
```

Or open `notebooks/water_risk_analysis.ipynb`. New to data-centre cooling? Start with [`docs/cooling_primer.md`](docs/cooling_primer.md).

## Data sources

* **NASA POWER** Daily API (MERRA-2), 2015 to 2024. Free with attribution.
* **CGWB**, *National Compilation on Dynamic Ground Water Resources of India, 2024*, Annexure II. Published under NDSAP / GODL.
* **Data centre list**, compiled from operator websites, PeeringDB and Data Center Map. The source URL for each row is in the CSV.

This project is not affiliated with CGWB or NASA.
