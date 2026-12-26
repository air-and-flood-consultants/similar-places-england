"""Turn the gaps of the made-up neighbourhoods into scores: results/metrics.json.

    python scripts/evaluate.py --raw <folder>

Run scripts/score.py first. The settings were chosen on half of the councils (scripts/choose.py). Every score here is of the other half.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from methods import World
from score import MIX, groups_of
from similar_places import tool
from similar_places.model import limits

ROOT = Path(__file__).resolve().parents[1]
MAIN = 2023
STARTS = range(2015, 2027)
LAST = 2026
DRAWS = 2000
NAMES = ["tool", "fit", "mix", "no_path", "path_only", "region_tenth", "council", "england"]


def load(raw: Path, which: str, starts=STARTS) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(raw / f"work/gaps_{which}_{s}.parquet") for s in starts], ignore_index=True)


def score(d: pd.DataFrame) -> dict:
    g = d.assign(size_of=d.gap.abs()).groupby("method", observed=True).size_of
    return {m: {"mean": round(float(x.mean()), 3), "middle": round(float(x.median()), 3), "nine_in_ten": round(float(x.quantile(0.9)), 3)} for m, x in g if len(x)}


def drawn(d: pd.DataFrame, r) -> np.ndarray:
    """The mean gap of each method (columns) when the councils are drawn again (rows)."""
    t = d.assign(x=d.gap.abs()).pivot_table(index="council", columns="method", values="x", aggfunc=["sum", "count"], observed=True)
    s, c = t["sum"][NAMES].to_numpy(), t["count"][NAMES].to_numpy()
    i = r.integers(0, len(s), (DRAWS, len(s)))
    return s[i].sum(1) / c[i].sum(1)


def against(d: pd.DataFrame, r) -> dict:
    """How much smaller the tool's mean gap is than each rival's, in per cent, with a 95% range."""
    now, b = score(d), drawn(d, r)
    out = {}
    for j, m in enumerate(NAMES[1:], 1):
        lo, hi = np.quantile(100 * (1 - b[:, 0] / b[:, j]), [0.025, 0.975])
        out[m] = {"smaller_by": round(100 * (1 - now["tool"]["mean"] / now[m]["mean"]), 1), "range": [round(float(lo), 1), round(float(hi), 1)]}
    return out


def with_limits(d: pd.DataFrame, base: pd.DataFrame, method: str = "tool") -> pd.DataFrame:
    """The gap that nine in ten like neighbourhoods stayed under, beside each gap."""
    out = []
    for s, x in d[d.method == method].groupby("start"):
        b = base[(base.method == method) & (base.start == s)]
        gaps = b.pivot(index="group", columns="year", values="gap")
        who = b.drop_duplicates("group").set_index("group").loc[gaps.index]
        one = x.drop_duplicates("group").set_index("group")
        lim = pd.DataFrame(limits(one["level"].to_numpy(), one["size"].to_numpy(), who["level"].to_numpy(), who["size"].to_numpy(), gaps.to_numpy()), index=one.index, columns=gaps.columns)
        out.append(x.assign(limit=lim.stack().reindex(pd.MultiIndex.from_arrays([x.group, x.year])).to_numpy()))
    d = pd.concat(out)
    return d.assign(under=d.gap.abs() <= d.limit)


def share(d: pd.DataFrame, r) -> dict:
    t = d.groupby("council").under.agg(["sum", "count"]).to_numpy()
    i = r.integers(0, len(t), (DRAWS, len(t)))
    b = t[i].sum(1)
    lo, hi = np.quantile(b[:, 0] / b[:, 1], [0.025, 0.975])
    return {"under": round(float(d.under.mean()), 3), "range": [round(float(lo), 3), round(float(hi), 3)], "middle_limit": round(float(d.limit.median()), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    raw = ap.parse_args().raw
    r = np.random.default_rng(5)
    base, test = load(raw, "choose"), load(raw, "test")
    w = World(raw)
    groups = groups_of(w, "test")
    kind = w.a.kind.str.startswith("Urban").to_numpy()
    region = w.a.region.to_numpy()
    g_kind = np.array(["London" if region[g[0]] == "London" else "other towns and cities" if kind[g].mean() > 0.5 else "rural places" for g in groups])
    test["kind"] = g_kind[test.group]
    three = test[(test.start == MAIN) & (test.year <= MAIN + 2)]
    m = {
        "months": ["2013-01", "2026-11"], "areas": len(w.a), "neighbourhoods": len(w.code), "may_compare": int(w.may.sum()), "listed_neighbourhoods": int((~w.may).sum()),
        "councils": {"choose": int(w.split().sum()), "test": int((~w.split()).sum())}, "made_up": {"choose": int(base.group.nunique()), "test": int(test.group.nunique())},
        "settings": dict(zip(("places", "even", "region", "deprivation", "council"), MIX)),
        "main": {"start": MAIN, "years": [MAIN, MAIN + 2], "methods": score(three), "against": against(three, r), "by_year": {str(y): score(d)["tool"] | {"region_tenth_nine": score(d)["region_tenth"]["nine_in_ten"]} for y, d in three.groupby("year")},
                 "by_kind": {k: score(d) | {"neighbourhoods": int(d.group.nunique()), "against": against(d, r)["region_tenth"]} for k, d in three.groupby("kind")}},
        "by_start": {str(s): {"methods": score(d := test[(test.start == s) & (test.year <= s + 2)]), "against": {k: v for k, v in against(d, r).items() if k in ("fit", "no_path", "region_tenth", "council")}} for s in STARTS},
    }
    lim = with_limits(test, base)
    rt = with_limits(test[(test.start == MAIN) & (test.method == "region_tenth")], base, "region_tenth")
    first3 = lim[(lim.start == MAIN) & (lim.year <= MAIN + 2)]
    half = first3.drop_duplicates("group")
    thirds = {k: np.quantile(half[k], [1 / 3, 2 / 3]) for k in ("level", "size")}
    m["limit"] = {
        "main": share(first3, r), "all_starts": share(lim, r),
        "main_region_tenth": share(rt[rt.year <= MAIN + 2], r),
        "by_kind": {k: share(d, r) for k, d in first3.groupby("kind")},
        "by_level": {n: share(d, r) for n, d in zip(("low", "middle", "high"), [first3[first3.level <= thirds["level"][0]], first3[(first3.level > thirds["level"][0]) & (first3.level <= thirds["level"][1])], first3[first3.level > thirds["level"][1]]])},
        "by_size": {n: share(d, r) for n, d in zip(("small", "middle", "large"), [first3[first3["size"] <= thirds["size"][0]], first3[(first3["size"] > thirds["size"][0]) & (first3["size"] <= thirds["size"][1])], first3[first3["size"] > thirds["size"][1]]])},
        "thirds": {k: [round(float(x), 1) for x in v] for k, v in thirds.items()},
        "by_start_and_year": {str(s): {str(y): share(x, r) for y, x in d.groupby("year")} for s, d in lim.groupby("start")},
    }
    # one place, every start and year: what the limit is for a neighbourhood of 5,000 people of working age
    m["example_limits"] = {}
    for level in (2, 4, 8):
        m["example_limits"][str(level)] = {}
        for s in STARTS:
            b = base[(base.method == "tool") & (base.start == s)]
            gaps = b.pivot(index="group", columns="year", values="gap")
            who = b.drop_duplicates("group").set_index("group").loc[gaps.index]
            v = limits(np.array([level]), np.array([5000]), who["level"].to_numpy(), who["size"].to_numpy(), gaps.to_numpy())[0]
            m["example_limits"][str(level)][str(s)] = {str(y): round(float(x), 2) for y, x in zip(gaps.columns, v)}
    if (raw / f"work/gaps_listed_{MAIN}.parquet").exists():
        d = pd.read_parquet(raw / f"work/gaps_listed_{MAIN}.parquet")
        d = d[d.year <= MAIN + 2]
        x = with_limits(d, base)
        m["pride_places"] = {"neighbourhoods": int(d.group.nunique()), "start": MAIN, "methods": score(d), "against": against(d, r), "limit": share(x, r), "mean_gap": round(float(x.gap.mean()), 3), "level": round(float(x.drop_duplicates("group").level.median()), 1)}
    f = raw / f"work/gaps_test_listed_too_{MAIN}.parquet"
    if f.exists():
        d = pd.read_parquet(f)
        m["with_listed_places"] = score(d[d.year <= MAIN + 2])["tool"]
    # how often a neighbourhood where nothing special is known crosses the limit at least once, and in both of the last two years on the same side
    p = first3.pivot(index="group", columns="year", values="under")
    side = np.sign(first3.pivot(index="group", columns="year", values="gap"))
    m["limit"]["crossed_once_in_three_years"] = round(float((~p).any(axis=1).mean()), 3)
    m["limit"]["crossed_last_two_years_same_side"] = round(float((~p[MAIN + 1] & ~p[MAIN + 2] & (side[MAIN + 1] == side[MAIN + 2])).mean()), 3)
    at = m["example_limits"]["4"]
    m["years_since"] = {str(k + 1): {"start_2023": at["2023"][str(MAIN + k)], "highest": max(v[str(int(s) + k)] for s, v in at.items() if int(s) + k <= 2025), "lowest": min(v[str(int(s) + k)] for s, v in at.items() if int(s) + k <= 2025)} for k in range(3)}
    v = tool.everywhere()
    has = np.isfinite(v["limits"][:, 2])
    third = lambda x: [round(float(q), 2) for q in np.quantile(x, [0.25, 0.5, 0.75])]  # noqa: E731
    m["england"] = {"with_limit": int(has.sum()), "without": int((~has).sum()), "limit_quarters": {str(j + 1): third(v["limits"][has, j]) for j in range(3)}, "third_year_people": third((v["limits"][:, 2] * v["size"] / 100)[has]), "third_year_share_of_claimants": third((v["limits"][:, 2] / v["level"])[has]), "level_2026": round(float(w.claim[:, -4:].sum() / w.pop[:, -4:].sum() * 100), 2)}
    monthly, people = np.load(raw / "work/monthly.npy").sum(0), np.load(raw / "work/people.npy").sum(0)
    months = pd.period_range("2013-01", "2026-11", freq="M").astype(str)
    rate = dict(zip(months, np.round(monthly / people[np.arange(len(months)) // 12] * 100, 2).tolist()))
    after = {k: x for k, x in rate.items() if "2020-04" <= k <= "2021-12"}
    m["england"] |= {"december_2025": rate["2025-12"], "january_2026": rate["2026-01"], "february_2020": rate["2020-02"], "highest_in_the_pandemic": max(after.values()), "highest_month": max(after, key=after.get)}
    # how much the limit differs from place to place, and from start to start with and without the starts that run into the pandemic
    ends = lambda x: [round(float(x.min()), 2), round(float(x.max()), 2)]  # noqa: E731
    third_year = v["limits"][has, 2]
    calm = np.array([x[str(int(s) + 2)] for s, x in at.items() if int(s) <= 2023 and s not in ("2018", "2019", "2020")])
    m["spread_of_the_third_year_limit"] = {"places_2023_tenths": [round(float(q), 2) for q in np.quantile(third_year, [0.1, 0.9])], "places_2023_ends": ends(third_year), "starts": [m["years_since"]["3"]["lowest"], m["years_since"]["3"]["highest"]], "starts_without_2018_to_2020": ends(calm)}
    # comparisons below nought: they stay in the test, and the tool gives no answer there
    tool_lines = test[test.method == "tool"]
    low = lambda d: int((d.groupby(["start", "group"]).line.min() < 0).sum())  # noqa: E731
    m["below_nought"] = {"main": low(tool_lines[(tool_lines.start == MAIN)]), "all_starts": low(tool_lines), "of": int(tool_lines.groupby(["start", "group"]).ngroups)}
    # the limits come from made-up neighbourhoods. How many of the 3,000 share ground with one real neighbourhood of those councils?
    shared = np.bincount(np.concatenate([np.unique(w.msoa[g]) for g in groups_of(w, "choose")]), minlength=len(w.code))[w.split()[w.m_council] & w.may]
    m["made_up_that_share_ground"] = {"middle": float(np.median(shared)), "most": int(shared.max())}
    m["areas_in_two_neighbourhoods"] = int((pd.read_parquet(raw / "work/areas.parquet").msoas > 1).sum())
    good = {"main": {k: v["mean"] for k, v in m["main"]["methods"].items()}, "less_than_region_tenth": m["main"]["against"]["region_tenth"], "limit": {k: v for k, v in m["limit"].items() if k != "by_start_and_year"}, "pride_places": m.get("pride_places", {}).get("limit"), "by_start_and_year": {s: {y: v["under"] for y, v in d.items()} for s, d in m["limit"]["by_start_and_year"].items()}}
    (ROOT / "data/how_good.json").write_text(json.dumps(good, indent=1) + "\n")
    # known cases for the tests: the tool must give the same gaps as the test did
    pick, known = np.random.default_rng(3).choice(len(groups), 24, replace=False), []
    code = w.a["first"].to_numpy()
    for j, g in enumerate(pick):
        s = 2015 + j % 12
        x = test[(test.method == "tool") & (test.group == g) & (test.start == s)].sort_values("year")
        known.append({"small_areas": code[groups[g]].tolist(), "start": s, "gaps": [round(float(v), 3) for v in x.gap]})
    (ROOT / "tests").mkdir(exist_ok=True)
    (ROOT / "tests/known.json").write_text(json.dumps(known) + "\n")
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/metrics.json").write_text(json.dumps(m, indent=1) + "\n")
    print({k: v["mean"] for k, v in m["main"]["methods"].items()}, m["main"]["against"]["region_tenth"], "\nstayed under the limit:", m["limit"]["main"], m["limit"]["all_starts"], "\n", m["years_since"], "\n", m["england"])


if __name__ == "__main__":
    main()
