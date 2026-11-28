# Water Intelligence for Data Centres: data

Public data used to look at water risk for Indian data centres.

- `scripts/fetch_cgwb_groundwater.py`, `scripts/clean_cgwb_groundwater.py`: district groundwater from the CGWB Dynamic Ground Water Resources 2024 assessment
- `scripts/fetch_nasa_power.py`: daily weather for Mumbai, Chennai, Hyderabad and Noida
- `scripts/fetch_power_climatology.py`: monthly 2015-2024 climatology (temperature, RH, wet-bulb, days with wet-bulb >= 24/26 C) at 30 data-centre locations

`data/processed/dc_locations.csv` lists the 30 data-centre districts (with coordinates) used for the climatology.

Outputs are in `data/processed/`, and source downloads are in `data/raw/`.

Sources: Central Ground Water Board (CGWB) and NASA POWER (https://power.larc.nasa.gov/). This project is not affiliated with either.

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/fetch_power_climatology.py
```
