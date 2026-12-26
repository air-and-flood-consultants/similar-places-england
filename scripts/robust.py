"""Does the result hold with other made-up neighbourhoods, other councils and another distance? And what is left of a change in a whole council?

    python scripts/robust.py --raw <folder> --part draws|distance|council      writes results/robust_<part>.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import methods
from methods import Task, World, made_up
from score import COUNCIL_FIT, MIX
from similar_places.model import Fit

ROOT = Path(__file__).resolve().parents[1]
START = 2023


def gaps(t: Task) -> dict:
    ways = {"tool": t.both(COUNCIL_FIT, MIX), "fit": t.fit(0.01, True, True, COUNCIL_FIT), "region_tenth": t.region_tenth("add"), "council": t.rest_of_council("ratio")}
    return {k: round(float(np.abs(t.gap(v)).mean()), 4) for k, v in ways.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--part", required=True, choices=("draws", "distance", "council"))
    o = ap.parse_args()
    w = World(o.raw)
    out = {}
    if o.part == "draws":
        # these divisions mix councils that the settings were chosen on with the others, so they show the scatter and are not a fresh test
        for seed in range(1, 21):
            out[str(seed)] = gaps(Task(w, made_up(w, ~w.split(seed), 1000, seed), START))
        less = [100 * (1 - v["tool"] / v["region_tenth"]) for v in out.values()]
        fit = [100 * (1 - v["tool"] / v["fit"]) for v in out.values()]
        near = [100 * (1 - v["tool"] / v["council"]) for v in out.values()]
        ends = lambda x: [round(min(x), 1), round(max(x), 1)]  # noqa: E731
        out = {"draws": out, "smaller_than_region_tenth": ends(less), "smaller_than_fit": ends(fit), "smaller_than_council": ends(near)}
    elif o.part == "council":
        # one more claimant in 100 in every place of a council after the start: how much of it is left in the gap of a neighbourhood there?
        t = Task(w, made_up(w, ~w.split(), 3000, 22)[:1000], START)
        t.alike(*MIX, "add")
        i, x = t.kept[MIX]
        side = lambda path, region, imd, council: np.hstack([path[:, : t.t], np.eye(9)[region] * 3, imd[:, None] / 10, np.eye(len(w.councils))[council] * COUNCIL_FIT])  # noqa: E731
        f, q = Fit(side(w.m_rate, w.m_region, w.m_imd, w.m_council), np.eye(len(w.councils))[w.m_council], w.may, 0.01), side(t.rate, t.region, t.imd, t.council)
        left = []
        for j in range(len(q)):
            learned = f.without(np.flatnonzero(t.banned[j]))
            mx, my, b = learned
            left.append(1 - (my + (q[j] - mx) @ b + x[j] @ f.left(i[j], learned))[t.council[j]])
        out = {"areas": len(left), "left_in_the_gap": {"middle": round(float(np.median(left)), 2), "tenths": [round(float(v), 2) for v in np.quantile(left, [0.1, 0.9])], "most": round(float(max(left)), 2)}}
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
            if metres == 2000:  # the first version had another council count for 0.5 in the choice of the 50 places
                out["2000"]["tool_with_the_first_council_setting"] = round(float(np.abs(t.gap(t.both(COUNCIL_FIT, (*MIX[:4], 0.5)))).mean()), 4)
    f = ROOT / "results" / f"robust_{o.part}.json"
    f.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out if o.part != "draws" else {k: v for k, v in out.items() if k != "draws"}, indent=1))


if __name__ == "__main__":
    main()
