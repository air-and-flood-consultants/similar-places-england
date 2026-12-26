"""Choose the method and its settings on half of the councils, with start years 2016 to 2020 (nothing after 2022 is read).

    python scripts/choose.py --raw <folder> --start 2016      (one start year and round, so that several can run side by side)
    python scripts/choose.py --raw <folder> --all             (all start years and rounds, about an hour)
    python scripts/choose.py --raw <folder> --join
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from methods import Task, World, made_up

MANY = 1500
STARTS = range(2016, 2021)


def tries(t: Task):
    """Name, how simple it is (1 is simplest), and a function that gives the line after the start."""
    for way in ("add", "ratio"):
        yield f"England, {way}", 1, lambda way=way: t.england(way)
        yield f"rest of council, {way}", 2, lambda way=way: t.rest_of_council(way)
        yield f"region and tenth, {way}", 3, lambda way=way: t.region_tenth(way)
        for k in (20, 50, 100):
            yield f"same level, {k}, {way}", 4, lambda k=k, way=way: t.same_level(k, way)
    for way in ("add", "ratio", "none"):
        for k in (10, 20, 50, 100):
            for window in (None, 3):
                yield f"same path, {k}, {window or 'all'} years, {way}", 5, lambda k=k, way=way, window=window: t.same_path(k, way, window)
        for k in (20, 50):
            for even in (0.0, 0.1, 1.0):
                yield f"weighted mix, {k}, even {even}, {way}", 6, lambda k=k, way=way, even=even: t.same_path(k, way, None, even)
    for s in (0.01, 0.1, 1.0):
        yield f"straight-line fit, {s}", 7, lambda s=s: t.fit(s)


def second(t: Task):
    """Added after the first look at the choosing councils: places that are also in the same region and about as deprived."""
    yield "region and tenth, add", 3, lambda: t.region_tenth("add")
    for region in (0.0, 0.5, 1.0, 2.0):
        for poor in (0.5, 1.0, 2.0):
            for council in (0.0, 0.5):
                for k, even in ((50, 1.0), (20, None)):
                    yield f"alike, {k}, {'plain mean' if even is None else 'mix'}, region {region}, deprivation {poor}, council {council}, add", 5.5 if even is None else 6, lambda a=(k, even, region, poor, council): t.alike(*a, "add")
    for s in (0.001, 0.01, 0.1):
        yield f"straight-line fit with deprivation, {s}", 7, lambda s=s: t.fit(s, True, True)


def third(t: Task):
    """Added after the second look: the edge of the council setting, and rivals that know the council but nothing about the path."""
    for council in (0.5, 1.0, 2.0):
        for poor in (0.25, 0.5):
            for k, even in ((50, 1.0), (50, 3.0), (100, 1.0)):
                yield f"alike, {k}, mix, region 1.0, deprivation {poor}, council {council}, add" + (f", even {even}" if even != 1 else ""), 6, lambda a=(k, even, 1.0, poor, council): t.alike(*a, "add")
    for k in (5, 10, 20):
        for level in (0.0, 0.5, 1.0):
            for poor in (0.5, 1.0):
                yield f"same council, no path, {k}, level {level}, deprivation {poor}", 4.5, lambda a=(k, level, 1.0, 1.0, poor): t.no_path(*a)
    for c in (1.0, 3.0, 10.0):
        yield f"straight-line fit with deprivation and council {c}, 0.01", 7, lambda c=c: t.fit(0.01, True, True, c)


def fourth(t: Task):
    """Added after the third look: the fit put right by the places most like the area, so that the line has named places in it."""
    for c in (10.0, 30.0):
        yield f"straight-line fit with deprivation and council {c}, 0.01", 7, lambda c=c: t.fit(0.01, True, True, c)
    mixes = [(k, even, 1.0, 0.5, near) for near in (0.0, 0.5, 1.0) for k, even in ((50, 1.0), (20, None))]
    for c in (3.0, 10.0, 30.0):  # 3 and 30 were added after the first review, when the fit no longer learned from the area itself
        for m in mixes:
            for share in (0.5, 1.0):
                yield f"fit with council {c} and alike, {m[0]}, {'plain mean' if m[1] is None else 'mix'}, council {m[4]}, share {share}", 8, lambda c=c, m=m, share=share: t.both(c, m, share, mixes)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--start", type=int, choices=STARTS)
    ap.add_argument("--join", action="store_true")
    ap.add_argument("--round", type=int, default=1, choices=(1, 2, 3, 4))
    ap.add_argument("--all", action="store_true")
    o = ap.parse_args()
    out, began = o.raw / "work", time.time()
    if o.start or o.all:
        w = World(o.raw)
        groups = made_up(w, w.split(), MANY, 11)
    for start in STARTS if o.all else [o.start] if o.start else []:
        t = Task(w, groups, start)
        for k in (1, 2, 3, 4) if o.all else (o.round,):
            tail, ways = {1: ("", tries), 2: ("_second", second), 3: ("_third", third), 4: ("_fourth", fourth)}[k]
            rows = [{"method": name, "rank": rank, "start": start, "year": h + 1, "mean": g.mean(), "middle": np.median(g), "nine": np.quantile(g, 0.9)} for name, rank, f in ways(t) for h, g in enumerate(np.abs(t.gap(f())).T)]
            pd.DataFrame(rows).to_csv(out / f"choose_{start}{tail}.csv", index=False)
            print(start, "round", k, "done", len(rows), f"in {time.time() - began:.0f} s", flush=True)
    if o.join:
        d = pd.concat([pd.read_csv(f) for s in STARTS for f in sorted(out.glob(f"choose_{s}*.csv"))]).drop_duplicates(["method", "start", "year"])
        s = d.groupby(["rank", "method"])[["mean", "middle", "nine"]].mean().reset_index().sort_values("mean")
        print(s.groupby("rank").head(6).round(4).to_string(index=False))
        best = s["mean"].min()
        pick = s[s["mean"] <= best * 1.02].sort_values(["rank", "mean"]).iloc[0]
        rivals = {k: s[s["rank"] == r].iloc[0].method for k, r in {"england": 1, "council": 2, "region_tenth": 3, "same_level": 4, "no_path": 4.5, "same_path": 5, "mix": 6, "fit": 7, "both": 8}.items() if (s["rank"] == r).any()}
        print("\npicked:", pick.method, round(pick["mean"], 4), "best", round(best, 4), "\n", json.dumps(rivals, indent=1))
        print(d[d.method.isin(list(rivals.values()))].pivot_table(index="method", columns=["start"], values="mean").round(3).to_string())
        # everything that was tried, by the round in which it was tried first
        first = {}
        for k, name in enumerate(("", "_second", "_third", "_fourth"), 1):
            for m in pd.read_csv(out / f"choose_2016{name}.csv").method.unique():
                first.setdefault(m, k)
        tried = {str(k): {m: round(float(x), 4) for m, x in sorted(zip(s.method, s["mean"]), key=lambda v: (v[1], v[0])) if first[m] == k} for k in range(1, 5)}
        (Path(__file__).resolve().parents[1] / "results/choosing.json").write_text(json.dumps({"made_up": MANY, "starts": list(STARTS), "mean_gap_by_round": tried}, indent=1) + "\n")


if __name__ == "__main__":
    main()
