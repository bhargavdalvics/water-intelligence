# Resume bullets and interview talking points

## Project title
**Water Intelligence for Data Centres: water-risk ranking of 161 Indian data centres** (Python, pandas, folium, NASA POWER, CGWB)

## Resume bullets (pick 2 or 3)

- Built a physics-based cooling-tower water model (psychrometric energy balance, chiller COP and blowdown) that turns 10 years of NASA POWER weather into monthly water use per kWh (1.8 to 2.7 L/kWh) for 30 Indian districts.
- Combined the model with CGWB 2024 groundwater data for 715 districts to score and rank 161 data centres. Found that 32% sit in over-exploited districts, compared with 14% of districts nationally.
- Estimated that Chennai's data centres would use about 6 billion litres a year, or 6.5% of the district's extractable groundwater. Showed that Navi Mumbai's "Safe" rating hides a pipeline equal to 13% of local groundwater.
- Tested the ranking under five weighting schemes (Spearman 0.77 to 0.99) and five engineering scenarios. Published a reproducible repo with an executed notebook, an interactive map and documented assumptions.

## Short version (one line)
Ranked water risk for 161 Indian data centres by combining a psychrometric cooling-water model, NASA weather data and CGWB groundwater data. 32% of them sit in over-exploited districts, against 14% of districts nationally.

## Talking points for interviews

**Why water?** Most data centres in India cool with evaporative towers, which use about 2 litres of water for every kWh of IT load. A 100 MW campus at 70% load needs roughly 1.2 billion litres a year.

**What's novel?** Public water-risk tools such as WRI Aqueduct work at basin scale and say nothing about cooling. This project links climate-driven cooling demand to local groundwater stress at district level.

**The surprising result:** groundwater labels don't tell the whole story. Thane is rated "Safe", but the planned Navi Mumbai cluster would still be large relative to its resource. Hyderabad's data centres sit in a Safe district next to an over-exploited one.

**Hot and dry beats hot and humid for water use.** A counter-intuitive physics point: dry air evaporates more water per kWh rejected, so Noida in April (2.6 L/kWh) uses more than Chennai at its most humid (about 2.0).

**Limitations you should raise yourself:**
- The model assumes evaporative cooling.
- Capacities are announced figures, and 75 are imputed.
- District groundwater isn't the same as actual water supply.
- The weather data is 50 km reanalysis.

Each of these is documented, with the sensitivity tests to back it up.

**What you'd do next:**
- Use block-level CGWB data instead of districts.
- Use IMD station data for design-day wet-bulb.
- Add surface-water and reservoir stress, such as Chennai's 2019 crisis.
- Model air-cooled and hybrid scenarios, trading water against energy.
- Add the water used to generate the electricity (indirect WUE).
