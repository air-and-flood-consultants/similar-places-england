"""Write the small tables in data/ that the tool and the page read.

    python scripts/build_data.py --raw <folder>

Run build_series.py and score.py first.
"""

from __future__ import annotations

import argparse
import gzip
import io
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STARTS = range(2015, 2027)


def save(name: str, **arrays):
    """An npz without time stamps, so the same input gives the same file."""
    import zipfile

    with zipfile.ZipFile(ROOT / "data" / name, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for k, v in arrays.items():
            b = io.BytesIO()
            np.lib.format.write_array(b, np.asarray(v), allow_pickle=False)
            z.writestr(zipfile.ZipInfo(k + ".npy", (2026, 1, 1, 0, 0, 0)), b.getvalue(), zipfile.ZIP_DEFLATED)
    print(name, f"{(ROOT / 'data' / name).stat().st_size / 1e6:.2f} MB")


def table(name: str, d: pd.DataFrame):
    (ROOT / "data" / name).write_bytes(gzip.compress(d.to_csv(index=False, lineterminator="\n").encode(), 9, mtime=0))
    print(name, f"{(ROOT / 'data' / name).stat().st_size / 1e6:.2f} MB", len(d))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    raw = ap.parse_args().raw
    work = raw / "work"
    (ROOT / "data").mkdir(exist_ok=True)
    a = pd.read_parquet(work / "areas.parquet")
    small = pd.read_parquet(work / "small_areas.parquet")
    old = pd.read_parquet(work / "old_areas.parquet")
    names = pd.read_csv(raw / "msoa_names.csv").set_index("msoa21cd")

    # neighbourhoods, in the order of their code
    code = np.unique(a.msoa)
    n = pd.DataFrame({"code": code, "name": names.msoa21hclnm.reindex(code).to_numpy()})
    first = a.drop_duplicates("msoa").set_index("msoa").loc[code]
    n["council"], n["region"] = first.council.to_numpy(), first.region.to_numpy()
    table("neighbourhoods.csv.gz", n)
    table("areas.csv.gz", pd.DataFrame({"neighbourhood": pd.Index(code).get_indexer(a.msoa), "council": a.council, "region": a.region, "kind": a.kind, "imd": a.imd.round(3), "e": a.e.round().astype(int), "n": a.n.round().astype(int), "town_deal": a.town_deal.astype(int), "pride_town": a.pride_town.astype(int), "pride_place": a.pride_place.astype(int)}))
    table("small_areas.csv.gz", pd.concat([
        pd.DataFrame({"code": small.lsoa21, "census": 2021, "area": small.area, "name": small.name}),
        pd.DataFrame({"code": old.lsoa11, "census": 2011, "area": old.area, "name": ""}).loc[lambda d: ~d.code.isin(small.lsoa21)],
    ]))

    monthly = np.load(work / "monthly.npy")
    if (monthly % 5).any():
        raise SystemExit("a count is not a multiple of 5")
    q = np.arange(monthly.shape[1]) // 3
    quarter = np.column_stack([monthly[:, q == i].sum(1) for i in range(q.max() + 1)]) // 5
    months = np.bincount(q)
    people = np.load(work / "people.npy")
    save("counts.npz", fives=np.diff(quarter, axis=1, prepend=0).astype(np.int16), months=months.astype(np.int8), people=np.diff(people, axis=1, prepend=0).astype(np.int32))

    # the made-up neighbourhoods: level and size at each start year, and the gap in each year after it
    level, size, gap, of = [], [], [], []
    for s in STARTS:
        d = pd.read_parquet(work / f"gaps_choose_{s}.parquet")
        d = d[d.method == "tool"]
        g = d.pivot(index="group", columns="year", values="gap").sort_index()
        one = d.drop_duplicates("group").set_index("group").loc[g.index]
        level.append(one.level.to_numpy())
        size.append(one["size"].to_numpy())
        gap.append(g.to_numpy())
        of += [(s, y) for y in g.columns]
    save("made_up.npz", level=np.round(np.column_stack(level) * 1000).astype(np.uint16), size=np.column_stack(size).astype(np.uint16), gap=np.round(np.hstack(gap) * 1000).astype(np.int16), of=np.array(of, np.int16))

    p = pd.read_parquet(work / "postcodes.parquet")
    p = p[p.doterm.isna()]
    s = p.pcds.str.replace(" ", "")
    front, back = s.str[:-3], s.str[-3:]
    fronts = np.array(sorted(front.unique()))
    num = pd.Index(fronts).get_indexer(front) * 6760 + back.str[0].astype(int) * 676 + back.str[1].map(ord).sub(65) * 26 + back.str[2].map(ord).sub(65)
    d = pd.DataFrame({"num": num.to_numpy(), "area": p.lsoa21cd.map(small.set_index("lsoa21").area).to_numpy()}).sort_values("num")
    if d.num.duplicated().any():
        raise SystemExit("a postcode is there twice")
    save("postcodes.npz", front=fronts, step=np.diff(d.num.to_numpy(), prepend=0).astype(np.int32), area=np.diff(d.area.to_numpy(), prepend=0).astype(np.int32))
    print("made-up sizes", np.quantile(np.column_stack(size)[:, 8], [0, 0.01, 0.5, 0.99, 1]), "levels", np.quantile(np.column_stack(level)[:, 8], [0, 0.01, 0.5, 0.99, 1]))


if __name__ == "__main__":
    main()
