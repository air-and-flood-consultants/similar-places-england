"""How much of a change in a whole council stays in the gap, by how many other neighbourhoods of the council can be used?

    python scripts/few.py            writes results/few.json. It needs only the tables in data/

One more claimant in 100 is added to every place of a council from the start on. The sums are straight lines in the later counts, so what is left in
the gap is worked out from the council's own column. The areas are the neighbourhoods of the ONS: all of them with four or fewer others to use, for
every start year, and up to 300 drawn at random from each larger group, for a start in 2023.
"""

from __future__ import annotations

import copy
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):  # two programs side by side, one core each
    os.environ[name] = "1"

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from similar_places import tables, tool  # noqa: E402
from similar_places.model import quarters_before  # noqa: E402

GROUPS = {"0": (0, 0), "1": (1, 1), "2": (2, 2), "3": (3, 3), "4": (4, 4), "5 to 9": (5, 9), "10 or more": (10, 999)}
MAIN, SAMPLE = 2023, 300


def usable() -> np.ndarray:
    """For each neighbourhood, how many others of its council can be used."""
    w = tables.world()
    return np.array([tool.others(tool.Area(np.flatnonzero(w.msoa == m))) for m in range(len(w.may))])


def left(start: int, who: list[int]) -> list[tuple]:
    """What is left in the gap for the neighbourhoods ``who``."""
    w, t, rows = tables.world(), quarters_before(start), []
    base = tool._fit(t)
    for m in who:
        a = tool.Area(np.flatnonzero(w.msoa == m))
        y = (w.m_council == a.council).astype(float)[:, None]
        fit = copy.copy(base)  # the same sums, with the council's own column as what comes later
        fit.y, fit.sy, fit.xy = y, y[w.may].sum(0), base.x[w.may].T @ y[w.may]
        learned = fit.without(np.flatnonzero(tool._out(a)))
        mx, my, b = learned
        q = np.concatenate([a.rate[:t], np.eye(9)[a.region] * 3, [a.imd / 10], np.eye(len(w.councils))[a.council] * tool.COUNCIL_FIT])
        _, i, x = tool.comparison(a, start)
        rows.append((start, m, float(1 - (my + (q - mx) @ b + x @ fit.left(i, learned))[0])))
    return rows


def main():
    w, free, rng = tables.world(), usable(), np.random.default_rng(4)
    jobs = [(s, np.flatnonzero(free <= 4).tolist()) for s in range(tool.FIRST_START, tool.LAST_YEAR + 1)]
    for lo, hi in list(GROUPS.values())[5:]:
        g = np.flatnonzero((free >= lo) & (free <= hi))
        jobs.append((MAIN, sorted(rng.choice(g, min(SAMPLE, len(g)), replace=False).tolist())))
    with ProcessPoolExecutor(2) as pool:
        rows = [r for part in pool.map(left, *zip(*jobs)) for r in part]
    start, m, v = (np.array(c) for c in zip(*rows))
    say = lambda x: {"areas": len(x), "middle": round(float(np.median(x)), 3), "lowest": round(float(x.min()), 3), "highest": round(float(x.max()), 3)}  # noqa: E731
    out = {}
    for name, (lo, hi) in GROUPS.items():
        g, who = (free[m] >= lo) & (free[m] <= hi), (free >= lo) & (free <= hi)
        out[name] = {"neighbourhoods": int(who.sum()), "listed": int((who & ~w.may).sum()), "start_2023": say(v[g & (start == MAIN)])}
        if hi <= 4:
            out[name]["every_start"] = say(v[g])
    (ROOT / "results/few.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
