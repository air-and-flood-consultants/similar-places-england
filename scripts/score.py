"""Work out the gap of every made-up neighbourhood for each start year. evaluate.py turns the gaps into scores.

    python scripts/score.py --raw <folder> --set choose|test|listed --first 2015 --last 2026

choose: 3,000 made-up neighbourhoods in the councils the settings were chosen on. Their gaps are what the tool compares with.
test:   3,000 in the other councils, held back from every choice.
listed: the Pride in Place neighbourhoods of phase 2 as they were before any of that money.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from methods import Task, World, made_up

MIX = (50, 1.0, 1.0, 0.5, 1.0)
"""How many places, how even, and what another region, ten points of deprivation and another council count for."""
COUNCIL_FIT = 10.0
MANY = 3000


def groups_of(w: World, which: str) -> list[np.ndarray]:
    half = w.split()
    if which == "choose":
        return made_up(w, half, MANY, 21)
    if which == "test":
        return made_up(w, ~half, MANY, 22)
    place = w.a.pride_place.to_numpy()
    return [np.flatnonzero(place & (w.msoa == m)) for m in np.unique(w.msoa[place])]


def methods(t: Task) -> dict:
    return {
        "tool": lambda: t.both(COUNCIL_FIT, MIX),
        "fit": lambda: t.fit(0.01, True, True, COUNCIL_FIT),
        "mix": lambda: t.alike(*MIX, "add"),
        "no_path": lambda: t.no_path(5, 0.5),
        "path_only": lambda: t.same_path(50, "none", None, 1.0),
        "region_tenth": lambda: t.region_tenth("add"),
        "council": lambda: t.rest_of_council("ratio"),
        "england": lambda: t.england("ratio"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--set", required=True, choices=("choose", "test", "listed"))
    ap.add_argument("--first", type=int, default=2015)
    ap.add_argument("--last", type=int, default=2026)
    ap.add_argument("--listed-too", action="store_true", help="let listed places into the comparison, to see what leaving them out does")
    o = ap.parse_args()
    began = time.time()
    w = World(o.raw, o.listed_too)
    groups = groups_of(w, o.set)
    tail = "_listed_too" if o.listed_too else ""
    if o.first <= 2015 or not (o.raw / f"work/groups_{o.set}.npz").exists():
        np.savez_compressed(o.raw / f"work/groups_{o.set}.npz", flat=np.concatenate(groups), many=[len(g) for g in groups])
    for start in range(o.first, o.last + 1):
        t = Task(w, groups, start, 12)
        out = []
        for name, f in methods(t).items():
            g = t.gap(line := f())
            for h in range(g.shape[1]):
                out.append(pd.DataFrame({"method": name, "group": np.arange(len(groups)), "start": start, "year": start + h, "gap": g[:, h].astype("float32"), "line": line[:, 4 * h : 4 * h + 4].mean(1).astype("float32")}))
        d = pd.concat(out)
        i = d.group.to_numpy()
        d = d.assign(council=t.council[i], level=t.level[i].astype("float32"), size=t.pop[i, t.t - 1].astype("int32"))
        d["method"] = d.method.astype("category")
        d.to_parquet(o.raw / f"work/gaps_{o.set}{tail}_{start}.parquet")
        print(o.set, start, f"{len(groups)} neighbourhoods, {time.time() - began:.0f} s", flush=True)


if __name__ == "__main__":
    main()
