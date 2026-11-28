"""How much do the results depend on the assumptions?

1. Risk-index weights: re-rank districts under alternative weightings and
   compare with the base ranking (Spearman rank correlation, top-5 overlap).
2. Cooling assumptions: recompute annual WUE under lower/higher cycles of
   concentration and chiller efficiency.

Writes outputs/sensitivity_weights.csv and outputs/sensitivity_wue.csv.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

import build_ranking as br
from cooling_model import CoolingAssumptions

WEIGHT_SCENARIOS = {
    "base (55/20/25)": (0.55, 0.20, 0.25),
    "equal (33/33/33)": (1 / 3, 1 / 3, 1 / 3),
    "groundwater only": (1.0, 0.0, 0.0),
    "groundwater + cluster (70/0/30)": (0.70, 0.0, 0.30),
    "climate-heavy (40/40/20)": (0.40, 0.40, 0.20),
}


def district_scores(ranking: pd.DataFrame, w) -> pd.Series:
    d = ranking.groupby(["state", "district"]).first()
    s = 100 * (w[0] * d["score_groundwater"] + w[1] * d["score_climate"] + w[2] * d["score_cluster"])
    return s.sort_values(ascending=False)


def weights_table(ranking: pd.DataFrame) -> pd.DataFrame:
    base = district_scores(ranking, WEIGHT_SCENARIOS["base (55/20/25)"])
    base_rank = base.rank(ascending=False)
    top5 = set(base.index[:5])
    rows = []
    for name, w in WEIGHT_SCENARIOS.items():
        s = district_scores(ranking, w)
        r = s.rank(ascending=False).reindex(base_rank.index)
        rho = np.corrcoef(base_rank.values, r.values)[0, 1]   # Pearson on ranks = Spearman
        rows.append({
            "scenario": name,
            "spearman_vs_base": round(rho, 3),
            "top5_overlap_with_base": len(top5 & set(s.index[:5])),
            "top5_districts": "; ".join(d for _, d in s.index[:5]),
        })
    return pd.DataFrame(rows)


def wue_table() -> pd.DataFrame:
    scenarios = {
        "base (CoC 4, COP 6)": CoolingAssumptions(),
        "better water treatment (CoC 6)": replace(CoolingAssumptions(), cycles_of_concentration=6.0),
        "poor water quality (CoC 2.5)": replace(CoolingAssumptions(), cycles_of_concentration=2.5),
        "efficient chillers (COP 7)": replace(CoolingAssumptions(), cop_ref=7.0),
        "older chillers (COP 4.5)": replace(CoolingAssumptions(), cop_ref=4.5),
    }
    out = []
    for name, a in scenarios.items():
        _, annual = br.model_weather(a)
        annual = annual.drop_duplicates(subset=["wue_annual", "lat"]).set_index("district")["wue_annual"]
        out.append(annual.rename(name))
    t = pd.concat(out, axis=1).round(2)
    t.index.name = "district"
    return t.sort_values("base (CoC 4, COP 6)", ascending=False)


def main():
    ranking = pd.read_csv(br.OUT / "dc_water_risk_ranking.csv")
    w = weights_table(ranking)
    w.to_csv(br.OUT / "sensitivity_weights.csv", index=False)
    print(w.to_string(index=False))
    t = wue_table()
    t.to_csv(br.OUT / "sensitivity_wue.csv")
    print(t.to_string())


if __name__ == "__main__":
    main()
