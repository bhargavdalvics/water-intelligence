# Data Centre Cooling and Water: A Primer

Almost every watt a server draws becomes heat, and the cheapest way to remove that heat is often to evaporate water. Evaporating water to reject 1 kWh of heat takes about 1.5 litres, so a data centre's cooling design and its local climate largely decide how thirsty it is.

- **PUE** (total facility energy ÷ IT energy) measures energy overhead. The global average has been flat at about 1.56 since 2020 \[3\].
- **WUE** (site water ÷ IT energy, in L/kWh) measures water. It runs from near 0 for dry-cooled sites to about 2.5 L/kWh for fully evaporative ones \[1\]\[7\].
- PUE and WUE trade off. Evaporative cooling saves electricity but spends water, and the extra electricity of dry cooling also has a water cost at the power plant \[2\]\[8\].
- Climate sets the bounds. A high **wet-bulb temperature** (hot and humid air) weakens evaporative cooling and cuts free-cooling hours. That describes most of India's data centre hubs.

## Why cooling matters

Cooling is the largest energy load in a data centre after the IT equipment itself, and the only one that uses meaningful water. US data centres used 176 TWh in 2023, 4.4% of national electricity, and could reach 6.7–12% by 2028 as AI grows \[2\].

Servers need inlet air within the ASHRAE TC 9.9 *recommended* envelope of 18–27 °C, with wider *allowable* classes (A1–A4) for short periods \[6\]. Operators who run closer to 27 °C, rather than the old habit of 20 °C, need less mechanical cooling and get more hours of free cooling from outside air or water.

## How data centre cooling works

Cooling moves heat from the chip to the outdoor air in a chain of loops, and the last link decides whether water is consumed. In a classic chilled-water plant the heat path runs like this \[4\]:

1. **Server fans** push room air across hot components. Hot exhaust is contained in a hot aisle so it does not mix with cold supply air.
2. **CRAH/CRAC units** (computer room air handlers or air conditioners) pass that air over coils filled with chilled water or refrigerant.
3. **Chillers** use a compressor to pump the heat from the chilled-water loop into a warmer condenser-water loop. This is where most cooling electricity goes.
4. **Heat rejection** dumps the heat outdoors, either through an air-cooled dry cooler (fans, no water) or an evaporative **cooling tower** (water evaporates into the air stream).

Operators cut chiller hours with **economisers**: airside economisers bring in cool outdoor air directly, and waterside economisers let the cooling tower chill the loop without the compressor when the weather allows \[2\]\[4\]. **Liquid cooling** shortens the chain. Direct-to-chip cold plates and immersion tanks carry heat away in liquid, which holds far more heat than air and needs pumps rather than fans \[4\]. That matters for AI racks, where chassis fans can take over 20% of energy in air-cooled systems \[8\]. The liquid loop is closed, but its heat still has to be rejected outdoors, dry or wet.

| Heat rejection approach | How it rejects heat | Energy use | On-site water use |
| --- | --- | --- | --- |
| Air-cooled chiller or dry cooler | Fans blow outdoor air over coils | Highest | Near zero, only for humidification \[2\] |
| Dry cooler with adiabatic assist | Sprays or wetted pads pre-cool air on hot days | Medium | Low, mostly in peak hours \[2\] |
| Airside economiser (± evaporative) | Filtered outdoor air cools the room directly | Lowest in cool, dry climates | Low to moderate \[2\] |
| Water-cooled chiller + cooling tower | Tower evaporates water to cool the condenser loop | Low | Highest, especially without economisers \[2\] |
| Direct evaporative (swamp) cooling | Air passes over wet media before entering the room | Very low | High, and weak in humid air \[8\] |

LBNL's modelling ranks water-cooled chillers without economisers as the thirstiest option and air-cooled systems without evaporative assist as the least thirsty \[2\].

## Why cooling consumes water

A cooling tower loses water three ways, and evaporation is by far the largest. Researchers estimate 70–80% of the water entering a tower evaporates; the rest leaves as blowdown \[8\].

- **Evaporation** removes heat. Each kilogram of water that evaporates absorbs about 2,400 kJ, so rejecting 1 kWh (3,600 kJ) of heat purely by evaporation takes roughly 1.5 litres. That matches an industry rule of thumb that 10 US gallons per minute cools about 1.5 MW \[8\].
- **Blowdown** (bleed-off) is water drained on purpose. Evaporation leaves dissolved minerals behind, so operators flush concentrated water to prevent scale and corrosion \[5\].
- **Drift** is droplets carried out with the exhaust air or by wind. Modern drift eliminators keep it small \[5\].

The make-up water a tower needs follows a simple mass balance from the US DOE, where *cycles of concentration* (C) is how many times the water is concentrated before it is drained \[5\]:

```latex
\text{Make-up} = \text{Evaporation} + \text{Blowdown}, \qquad \text{Blowdown} = \frac{\text{Evaporation}}{C - 1}
```

Raising C from 3 to 6 cuts blowdown from half of evaporation to one fifth of it. Hard source water, common in Indian groundwater, limits how high C can go without treatment.

**Indirect water** is the second, often larger share. Thermal power plants also evaporate water in their own cooling towers. A 2016 LBNL study found about 83% of the water attributable to US data centres was consumed at power plants, not on site \[8\]. India's grid was about 78% fossil-fuelled in 2024 \[10\], so electricity-heavy dry cooling still carries a water cost upstream.

## Measuring it: PUE and WUE

Both metrics come from The Green Grid and divide by the same denominator, IT energy, so they can be read side by side \[1\]\[4\].

```latex
\text{PUE} = \frac{\text{Total facility energy (kWh)}}{\text{IT equipment energy (kWh)}} \qquad \text{WUE} = \frac{\text{Annual site water use (L)}}{\text{IT equipment energy (kWh)}}
```

PUE has no unit and a floor of 1.0. WUE, introduced in 2011 and now standardised as ISO/IEC 30134-9, is in L/kWh (equal to m³/MWh) \[1\]\[7\]. A **source WUE** variant adds the water used to generate the site's electricity, which captures the indirect share described above \[2\].

| Benchmark | PUE | WUE (L/kWh) | Source |
| --- | --- | --- | --- |
| Global average, Uptime Institute survey, 2024 | 1.56 | not reported | \[3\] |
| US average, LBNL model, 2023 | 1.4 | about 0.36 (site) | \[2\] |
| US projection, LBNL, 2028 | 1.15–1.35 | 0.45–0.48 (site) | \[2\] |
| Equinix global portfolio, 2023 | not given | 1.07 (1.63 at evaporative sites) | \[7\] |
| NREL research data centre (best practice) | 1.06 | 0.7 | \[4\] |
| Fully air-cooled site, no evaporation | higher | about 0 | \[7\] |
| Fully evaporative site | lower | up to about 2.5 | \[7\] |

The global PUE average fell from about 2.5 when Uptime began tracking it, to 1.98 in 2011, and has hovered around 1.55–1.59 since 2020 \[3\].

**How they relate.** Evaporative cooling replaces compressor work with evaporation, so it lowers PUE and raises WUE. Switching to dry cooling does the reverse, and because more electricity means more power-plant water, total water use can rise even as site WUE falls \[7\]\[8\]. The two metrics should always be reported together, along with the climate.

**Limits of WUE.** It is an annual average, so it hides summer peaks when local water is scarcest. It also treats potable, recycled and groundwater the same, and operators calculate it in different ways \[7\]\[10\]. For a water-risk study, absolute litres withdrawn, the water source and the local stress level matter as much as the ratio.

## How climate drives water use

The outdoor **wet-bulb temperature** is the single most useful climate variable for cooling water. It is the temperature air reaches when water evaporates into it until it is saturated, so it combines heat and humidity in one number. Dry air has a wet bulb well below its air temperature; very humid air has a wet bulb close to it.

A cooling tower cannot chill water below the entering wet bulb. The gap between the two, called the *approach*, is rarely designed below about 5 °F (roughly 3 °C) because towers get very large and costly \[11\]. That sets three effects:

- **Hot, humid air (high wet bulb)** keeps tower water warm. Chillers then work harder, PUE rises, and the extra compressor heat must also be rejected, so more water evaporates in total. Direct evaporative cooling barely works in these conditions \[8\].
- **Hot, dry air (low wet bulb, high air temperature)** is where evaporation is most effective and most tempting. Sites lean on it heavily, which pushes WUE up in exactly the months when local water is scarce \[7\].
- **Cool weather** opens up *free cooling*: economisers cover the load with outdoor air or tower water alone, and facilities may switch to dry operation, lowering both PUE and WUE \[2\]\[7\].

So the same design can have very different WUE in different cities, and in different months in one city. Annual WUE disclosures hide this seasonality \[10\]. For the project, NASA POWER provides daily air temperature, relative humidity and wet-bulb temperature at 2 m, which are enough to estimate free-cooling hours and an evaporative load profile for each hub city.

## Why this matters for India

India is adding data centre capacity fast, in hot and often humid cities, on top of stressed groundwater, and with little standard water disclosure. Capacity passed 1.5 GW by September 2025, with about $94 billion committed since 2019 \[12\]. It is concentrated in a few hubs:

| Hub | Share of India's capacity, Sep 2025 \[12\] | Climate for cooling |
| --- | --- | --- |
| Mumbai | 53% | Coastal, humid year-round, high wet bulb |
| Chennai | 20% | Coastal, hot and humid year-round |
| Delhi NCR (incl. Noida) | 10% | Hot and dry before the monsoon, humid during it, cool winters |
| Bengaluru | 7% | Milder, at altitude |

The groundwater picture is uneven. Nationally, 60.5% of extractable groundwater is already drawn, and 11.1% of the 6,746 assessment units are over-exploited, with another 13.6% critical or semi-critical (CGWB 2024) \[13\]. Globally, about a quarter of data centres already sit in areas with at least one month of water scarcity a year \[9\].

Disclosure is thin. Operators report total withdrawals inconsistently, some report no WUE at all, and those that do give company-wide figures with little context \[10\]. That gap is the opening for this project:

- **Map exposure.** Join each data centre's district to its CGWB groundwater category.
- **Model climate demand.** Use NASA POWER wet-bulb data to estimate seasonal evaporative load and free-cooling hours per city.
- **Estimate water at risk.** Combine capacity, an assumed PUE/WUE by cooling type and local stress to rank sites, then test how dry cooling or liquid cooling would change the ranking, including indirect water from a grid that was about 78% fossil-fuelled in 2024 \[10\].

## Sources

1. The Green Grid, [WP#35: Water Usage Effectiveness (WUE)](https://thegreengrid.org/en/resources/library-and-tools/238-WP), 2011.
2. Shehabi et al., Lawrence Berkeley National Laboratory, [2024 United States Data Center Energy Usage Report](https://eta-publications.lbl.gov/sites/default/files/2024-12/us_data_center_energy_usage_report_lbnl-2001637.pdf), December 2024.
3. Uptime Institute Global Data Center Survey 2024, as summarised by Upsite, [Rack density rises while PUE and outage frequency remain flat](https://www.upsite.com/blog/data-center-trends-rack-density-rises-while-pue-and-outage-frequency-remain-flat/).
4. US DOE Federal Energy Management Program, [Cooling Water Efficiency Opportunities for Federal Data Centers](https://www.energy.gov/cmei/femp/cooling-water-efficiency-opportunities-federal-data-centers).
5. US DOE Federal Energy Management Program, [Cooling Towers: Understanding Key Components](https://www1.eere.energy.gov/femp/pdfs/waterfs_coolingtowers.pdf) (fact sheet).
6. Data Center Frontier, [Understanding Data Center Temperature Guidelines](https://www.datacenterfrontier.com/special-reports/article/11431300/understanding-data-center-temperature-guidelines) (ASHRAE TC 9.9 thermal guidelines).
7. Equinix, [What Is Water Usage Effectiveness (WUE) in Data Centers?](https://blog.equinix.com/blog/2024/11/13/what-is-water-usage-effectiveness-wue-in-data-centers/), November 2024.
8. The Register, [How datacenters use water, and why kicking the habit is nearly impossible](https://www.theregister.com/2025/01/04/how_datacenters_use_water/), January 2025.
9. Rosa and Sangiorgio, World Economic Forum, [A quarter of all data centres are now in water-stressed areas](https://www.weforum.org/stories/climate-action-and-waste-reduction/research-data-centres-water-scarcity-understanding-risk).
10. Down To Earth, [India's digital thirst: what data centre giants aren't saying about their water use](https://www.downtoearth.org.in/science-technology/indias-digital-thirst-what-data-centre-giants-arent-saying-about-their-water-use).
11. Brentwood Industries, [Cooling tower approach and range explained](https://brentwoodindustries.com/resources/learning-center/cooling-tower/approach-range-explained).
12. CBRE India data centre report, via India TV, [India's data centre capacity soars past 1.5 GW; Mumbai hosts 53%](https://www.indiatvnews.com/technology/news/india-s-data-centre-capacity-soars-past-1-5-gw-mumbai-hosts-53-of-total-2025-11-12-1017192), November 2025.
13. Central Ground Water Board, Dynamic Ground Water Resources Assessment 2024, as summarised by [GKToday](https://www.gktoday.in/groundwater-resource-assessment-report-2024/).

The 1.5 L/kWh evaporation figure in the water section is a physics estimate (latent heat of water about 2,400 kJ/kg near tower temperatures), cross-checked against \[8\].
