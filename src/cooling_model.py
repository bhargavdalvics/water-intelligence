"""Climate-driven cooling water model for data centres.

Estimates how much water an evaporative cooling tower consumes per kWh of IT
load (site WUE, L/kWh) from monthly weather: dry-bulb temperature, relative
humidity and wet-bulb temperature.

The model is deliberately simple and transparent. Every assumption is a named
parameter in `CoolingAssumptions` so it can be changed and tested.

Chain of reasoning
------------------
1. Heat to reject = IT load + chiller compressor work.  Chiller efficiency
   (COP) falls as the wet-bulb temperature rises, because the cooling tower
   can only cool condenser water to a few degrees above wet-bulb.
2. A cooling tower rejects that heat to air.  Air enters at ambient conditions
   and leaves close to saturated.  The share of heat carried away as latent
   heat (evaporated water) comes from a psychrometric energy balance, so hot,
   dry air evaporates more water per kWh than mild, humid air.
3. Evaporation = latent heat / latent heat of vaporisation.
4. Blowdown (water drained to stop minerals building up) adds
   evaporation / (cycles of concentration - 1).
5. Site WUE = (evaporation + blowdown) / IT energy.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

P_SEA_LEVEL_KPA = 101.325


@dataclass(frozen=True)
class CoolingAssumptions:
    approach_c: float = 4.0          # cold water leaves the tower this far above wet-bulb
    range_c: float = 5.5             # temperature drop of condenser water across the tower
    cop_ref: float = 6.0             # chiller COP when wet-bulb = wb_ref_c
    cop_slope_per_c: float = 0.15    # COP lost per 1 C of wet-bulb above wb_ref_c
    wb_ref_c: float = 20.0
    cop_min: float = 3.0
    cop_max: float = 8.0
    other_overhead: float = 0.12     # UPS losses, lighting, fans etc. as a share of IT (for PUE)
    cycles_of_concentration: float = 4.0
    pressure_kpa: float = P_SEA_LEVEL_KPA


def sat_vapour_pressure_kpa(t_c):
    """Tetens equation, kPa."""
    t_c = np.asarray(t_c, dtype=float)
    return 0.61078 * np.exp(17.27 * t_c / (t_c + 237.3))


def humidity_ratio(t_c, rh_pct, p_kpa=P_SEA_LEVEL_KPA):
    """kg water per kg dry air."""
    pv = np.asarray(rh_pct, dtype=float) / 100.0 * sat_vapour_pressure_kpa(t_c)
    return 0.622 * pv / (p_kpa - pv)


def enthalpy_kj_per_kg(t_c, w):
    """Moist-air enthalpy per kg dry air."""
    t_c = np.asarray(t_c, dtype=float)
    return 1.006 * t_c + w * (2501.0 + 1.86 * t_c)


def latent_heat_kj_per_kg(t_c):
    return 2501.0 - 2.361 * np.asarray(t_c, dtype=float)


def chiller_cop(wetbulb_c, a: CoolingAssumptions = CoolingAssumptions()):
    cop = a.cop_ref - a.cop_slope_per_c * (np.asarray(wetbulb_c, dtype=float) - a.wb_ref_c)
    return np.clip(cop, a.cop_min, a.cop_max)


def tower_latent_fraction(t_db_c, rh_pct, wetbulb_c, a: CoolingAssumptions = CoolingAssumptions()):
    """Share of rejected heat that leaves as evaporated water.

    Exit air is assumed saturated at the mean condenser-water temperature.
    Values above 1 are physical: hot dry inlet air is cooled by the tower, so
    evaporation carries away the water's heat *and* some of the air's heat.
    """
    t_cold = np.asarray(wetbulb_c, dtype=float) + a.approach_c
    t_hot = t_cold + a.range_c
    t_exit = (t_cold + t_hot) / 2.0

    w_in = humidity_ratio(t_db_c, rh_pct, a.pressure_kpa)
    h_in = enthalpy_kj_per_kg(t_db_c, w_in)
    w_out = humidity_ratio(t_exit, 100.0, a.pressure_kpa)
    h_out = enthalpy_kj_per_kg(t_exit, w_out)

    dh = h_out - h_in
    latent = (w_out - w_in) * latent_heat_kj_per_kg(t_exit)
    frac = np.where(dh > 1e-6, latent / np.maximum(dh, 1e-6), 1.0)
    return np.clip(frac, 0.5, 1.6), t_exit


def site_wue(t_db_c, rh_pct, wetbulb_c, a: CoolingAssumptions = CoolingAssumptions()):
    """Return dict of arrays: cop, pue, latent_fraction, evaporation, blowdown and WUE (L per kWh IT)."""
    cop = chiller_cop(wetbulb_c, a)
    heat_per_kwh_it = 1.0 + 1.0 / cop                # kWh of heat to reject per kWh IT
    frac, t_exit = tower_latent_fraction(t_db_c, rh_pct, wetbulb_c, a)
    evap_l = heat_per_kwh_it * 3600.0 * frac / latent_heat_kj_per_kg(t_exit)   # 1 kg = 1 L
    blowdown_l = evap_l / (a.cycles_of_concentration - 1.0)
    pue = 1.0 + 1.0 / cop + a.other_overhead
    return {
        "cop": cop,
        "pue": pue,
        "latent_fraction": frac,
        "evap_l_per_kwh": evap_l,
        "blowdown_l_per_kwh": blowdown_l,
        "wue_l_per_kwh": evap_l + blowdown_l,
    }


if __name__ == "__main__":
    # Sanity check on typical conditions
    for label, t, rh, wb in [
        ("Mumbai monsoon", 28.0, 85.0, 26.0),
        ("Noida May (hot, dry)", 34.0, 30.0, 21.5),
        ("Noida January", 14.0, 75.0, 11.5),
        ("Bengaluru annual", 24.0, 65.0, 19.0),
    ]:
        r = site_wue(t, rh, wb)
        print(f"{label:22s} COP {float(r['cop']):.2f}  PUE {float(r['pue']):.2f}  "
              f"latent {float(r['latent_fraction']):.2f}  WUE {float(r['wue_l_per_kwh']):.2f} L/kWh")
