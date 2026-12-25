"""Does the result hold with other made-up neighbourhoods, other councils and another distance? Adds to results/robust.json.

    python scripts/robust.py --raw <folder> --part draws|distance
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import methods
from methods import Task, World, made_up
from score import COUNCIL_FIT, MIX

ROOT = Path(__file__).resolve().parents[1]
START = 2023


def gaps(t: Task) -> dict:
    ways = {"tool": t.both(COUNCIL_FIT, *MIX), "fit": t.fit(0.01, True, True, COUNCIL_FIT), "region_tenth": t.region_tenth("add"), "council": t.rest_of_council("ratio")}
    return {k: round(float(np.abs(t.gap(v)).mean()), 4) for k, v in ways.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--part", required=True, choices=("draws", "distance"))
    o = ap.parse_args()
    w = World(o.raw)
    out = {}
    if o.part == "draws":
        # these divisions mix councils that the settings were chosen on with the others, so they show the scatter and are not a fresh test
        for seed in range(1, 21):
            out[str(seed)] = gaps(Task(w, made_up(w, ~w.split(seed), 1000, seed), START))
        less = [100 * (1 - v["tool"] / v["region_tenth"]) for v in out.values()]
        fit = [100 * (1 - v["tool"] / v["fit"]) for v in out.values()]
        out = {"draws": out, "smaller_than_region_tenth": [round(min(less), 1), round(max(less), 1)], "smaller_than_fit": [round(min(fit), 1), round(max(fit), 1)]}
    else:
        groups = made_up(w, ~w.split(), 3000, 22)
        for metres in (0, 2000, 5000):
            methods.NEAR = metres
            t = Task(w, groups, START)
            out[str(metres)] = gaps(t)
            i, x = t.kept[MIX]
            out[str(metres)]["weight_in_same_council"] = round(float((x * (w.m_council[i] == t.council[:, None])).sum(1).mean()), 3)
            out[str(metres)]["weight_in_same_region"] = round(float((x * (w.m_region[i] == t.region[:, None])).sum(1).mean()), 3)
            out[str(metres)]["places_with_1_percent"] = round(float((x > 0.01).sum(1).mean()), 1)
    f = ROOT / "results" / f"robust_{o.part}.json"
    f.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out if o.part == "distance" else {k: v for k, v in out.items() if k != "draws"}, indent=1))


if __name__ == "__main__":
    main()
