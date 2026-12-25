"""Join the downloads into one table of small areas that mean the same ground from 2013 to 2026.

    python scripts/build_series.py --raw <folder>

Writes <folder>/work/areas.parquet (one row for each area), claimants.npy and people.npy (area by quarter and area by year).

The count uses the small areas of the 2011 census until 2025 and those of 2021 from 2026. Where the census office split, merged or redrew
small areas, all the pieces that touch each other in its look-up table are put together, so each of our areas has the same border all the way.
"""

from __future__ import annotations

import argparse
import html
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

YEARS = range(2013, 2027)


def groups(raw: Path) -> tuple[pd.Series, pd.Series]:
    """The number of our area for each small area of 2011 and of 2021."""
    k = pd.read_parquet(raw / "lsoa11_lsoa21.parquet")
    k = k[k.LSOA11CD.str.startswith("E") & k.LSOA21CD.str.startswith("E")]
    old, new = pd.Index(sorted(k.LSOA11CD.unique())), pd.Index(sorted(k.LSOA21CD.unique()))
    a, b = old.get_indexer(k.LSOA11CD), new.get_indexer(k.LSOA21CD) + len(old)
    n = len(old) + len(new)
    _, label = connected_components(coo_matrix((np.ones(len(k)), (a, b)), shape=(n, n)), directed=False)
    # number our areas in the order of their first code of 2021
    order = pd.Series(label[len(old):], index=new).drop_duplicates()
    number = pd.Series(np.arange(len(order)), index=order.to_numpy())
    return pd.Series(number[label[: len(old)]].to_numpy(), old), pd.Series(number[label[len(old):]].to_numpy(), new)


def rows_of(page: str, at_least: int = 12) -> list[list[str]]:
    """The cells of every long table of a page, without its first row."""
    out = []
    for t in re.findall(r"<table.*?</table>", page, re.S):
        r = [[" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", y, re.S)] for y in re.findall(r"<tr.*?</tr>", t, re.S)]
        if len(r) > at_least:
            out += r[1:]
    return out


def plain(s: str) -> str:
    return re.sub(r"[^a-z]+", " ", str(s).lower().replace("&", "and")).strip()


TOWN = {  # the name on the government's list -> the names of built-up areas, where they differ
    "Ashfield (joint Kirkby & Sutton)": ["Kirkby-in-Ashfield", "Sutton in Ashfield"], "Barrow": ["Barrow-in-Furness"], "Clifton (Nottingham)": ["Clifton (Nottingham)"],
    "Newark": ["Newark-on-Trent"], "Staveley (Derbyshire)": ["Staveley (Chesterfield)"], "Blyth": ["Blyth (Northumberland)"], "Cheadle": ["Cheadle (Stockport)"], "Dudley": ["Dudley (Dudley)"], "Nelson": ["Nelson (Pendle)"], "Preston": ["Preston (Preston)"],
    "St Helens": ["St Helens (St. Helens)"], "St Ives": ["St Ives (Cornwall)"], "Swindon": ["Swindon (Swindon)"], "Carlton": ["Carlton (Gedling)"],
}
PLACE = {"Hapurhey South & Monsall": "Harpurhey South & Monsall", "Biddick Hill": "Biddick Hall"}
"""Slips on the government's list."""
COUNCIL = {"cumberland": ["allerdale", "carlisle", "copeland"], "westmorland and furness": ["barrow in furness", "eden", "south lakeland"], "somerset": ["sedgemoor", "mendip", "south somerset", "somerset west and taunton"]}
"""Councils that were joined in 2023. The Library's names still use the old ones."""
ELSEWHERE = ("Wales", "Scotland", "Northern Ireland", "Highland", "Islands")


def schemes(raw: Path, a: pd.DataFrame, towns: pd.DataFrame, names: pd.DataFrame) -> pd.DataFrame:
    """For each small area of 2021, the scheme lists it is on. A name that is not found stops the run, so none is passed over in silence."""
    text = {f: (raw / f"{f}.html").read_text(encoding="utf-8") for f in ("town_deals", "pride_phase1", "pride_phase2", "pride_phase2_more")}
    bua = towns.drop_duplicates("BUA22CD").assign(key=lambda d: d.BUA22NM.map(plain))
    missing = []

    def find(name: str) -> list[str]:
        out = []
        for want in TOWN.get(name, [name]):
            hit = bua[bua.key == plain(want)]
            if hit.empty:
                hit = bua[bua.key == plain(re.sub(r"\(.*\)", "", want))]
            if hit.empty:
                hit = bua[bua.BUA22NM.str.replace(r"\s*\(.*\)", "", regex=True).map(plain) == plain(re.sub(r"\(.*\)", "", want))]
            if hit.empty:
                missing.append((want, bua[bua.key.str.contains(plain(want).split()[0])].BUA22NM.head(8).tolist()))
            elif len(hit) > 1:
                missing.append((want, hit.BUA22NM.tolist()))
            out += hit.BUA22CD.tolist()
        return out

    deal = [c for r in rows_of(text["town_deals"]) for c in find(r[0])]
    region = bua.set_index("BUA22CD").RGN22NM.map(plain).str.replace("^east of england$", "east", regex=True)
    for r in rows_of(text["town_deals"]):
        for c in find(r[0]):
            if plain(r[2]).split()[0:2] != region[c].split()[0:2] and region[c] != "east":
                print("  another region on the list:", r[0], r[2], region[c])
    one = [c for r in rows_of(text["pride_phase1"]) if not any(x in r[0] for x in ELSEWHERE) for c in find(r[2])]
    names = names.assign(key=names.msoa21hclnm.map(plain), council=names.localauthorityname.map(plain))
    two = []
    for r in rows_of(text["pride_phase2"], 20) + rows_of(text["pride_phase2_more"], 20):
        many, council = int(r[1]), plain(r[0])
        cell = r[2]
        parts = [cell] if many == 1 else re.split(r";", cell) if ";" in cell else re.split(r",", cell)
        if len(parts) != many:
            missing.append((r, "not as many names as neighbourhoods"))
        for p in parts:
            p = PLACE.get(p.strip(), p)
            near = names[names.council.isin(COUNCIL.get(council, []) + [council])]
            hit = near[near.key == plain(p)]
            if hit.empty:
                hit = near[near.key == plain(re.sub(r"\(.*\)", "", p))]
            if len(hit) != 1:
                missing.append((r[0], p, near.msoa21hclnm[lambda s: s.map(plain).str.contains(plain(p).split()[0])].tolist()))
            two += hit.msoa21cd.tolist()
    print(f"scheme lists: {len(set(deal))} town deal towns, {len(set(one))} Pride in Place towns, {len(set(two))} Pride in Place neighbourhoods")
    if missing:
        raise SystemExit("not found or not single:\n" + "\n".join(map(str, missing)))
    town = a.lsoa21.map(towns.set_index("LSOA21CD").BUA22CD)
    return pd.DataFrame({"town_deal": town.isin(deal), "pride_town": town.isin(one), "pride_place": a.msoa.isin(two)})


def postcodes(raw: Path) -> pd.DataFrame:
    f = raw / "work/postcodes.parquet"
    if not f.exists():
        z = zipfile.ZipFile(raw / "onspd.zip")
        big = max(z.infolist(), key=lambda x: x.file_size)
        use = ["pcds", "doterm", "east1m", "north1m", "lsoa21cd", "msoa21cd"]
        parts = [c[c.lsoa21cd.str.startswith("E01", na=False)] for c in pd.read_csv(z.open(big), usecols=use, chunksize=400_000, dtype=str)]
        pd.concat(parts, ignore_index=True).to_parquet(f)
    return pd.read_parquet(f)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    raw = ap.parse_args().raw
    work = raw / "work"
    work.mkdir(exist_ok=True)
    old, new = groups(raw)
    n = int(new.max()) + 1
    print(f"{len(old):,} small areas of 2011 and {len(new):,} of 2021 make {n:,} areas with one border")

    p = postcodes(raw)
    towns, kind, council = (pd.read_parquet(raw / f"lsoa21_{x}.parquet") for x in ("town", "kind", "council"))
    names = pd.read_csv(raw / "msoa_names.csv")
    imd = pd.read_csv(raw / "iod2019.csv", usecols=lambda c: c.startswith(("LSOA code", "Index of Multiple Deprivation (IMD) Score", "Total population"))).set_axis(["lsoa11", "score", "pop"], axis=1)

    s = pd.DataFrame({"lsoa21": new.index, "area": new.to_numpy()})
    live = p[p.doterm.isna()].assign(e=lambda d: d.east1m.astype(float), n=lambda d: d.north1m.astype(float))
    where = live.groupby("lsoa21cd")[["e", "n"]].mean()
    s["msoa"] = s.lsoa21.map(p.drop_duplicates("lsoa21cd").set_index("lsoa21cd").msoa21cd)
    s["name"] = s.lsoa21.map(council.set_index("LSOA21CD").LSOA21NM)
    s["council"] = s.lsoa21.map(council.set_index("LSOA21CD").LAD26NM)
    s["region"] = s.lsoa21.map(towns.set_index("LSOA21CD").RGN22NM)
    s["kind"] = s.lsoa21.map(kind.set_index("LSOA21CD").RUC21NM)
    s["town"] = s.lsoa21.map(towns.set_index("LSOA21CD").BUA22NM)
    s[["e", "n"]] = where.reindex(s.lsoa21).to_numpy()
    print("gaps:", s.isna().sum().to_dict())
    s = pd.concat([s, schemes(raw, s, towns, names)], axis=1)
    s.to_parquet(work / "small_areas.parquet")
    pd.DataFrame({"lsoa11": old.index, "area": old.to_numpy()}).to_parquet(work / "old_areas.parquet")

    pop = pd.read_parquet(raw / "population.parquet").reindex(new.index)
    people = np.column_stack([np.bincount(new, pop[str(min(y, 2025))], n) for y in YEARS])
    months = []
    for m in pd.period_range("2013-01", "2026-11", freq="M").astype(str):
        d = pd.read_parquet(raw / "claimants" / f"{m}.parquet").set_index("area").claimants
        ix = old if m < "2026-01" else new
        v = d.reindex(ix.index)
        if v.isna().any():
            raise SystemExit(f"{m}: {v.isna().sum()} areas without a count")
        months.append(np.bincount(ix, v, n))
    monthly = np.column_stack(months).astype(np.int32)
    np.save(work / "monthly.npy", monthly)
    np.save(work / "people.npy", people.astype(np.int32))

    a = s.groupby("area").agg(first=("lsoa21", "first"), pieces=("lsoa21", "size"), msoas=("msoa", "nunique"), msoa=("msoa", lambda x: x.mode().iloc[0]), name=("name", "first"), council=("council", lambda x: x.mode().iloc[0]), region=("region", "first"), kind=("kind", "first"), e=("e", "mean"), n=("n", "mean"), town_deal=("town_deal", "any"), pride_town=("pride_town", "any"), pride_place=("pride_place", "any"))
    d = imd.assign(area=imd.lsoa11.map(old))
    a["imd"] = d.assign(x=d.score * d["pop"]).groupby("area").x.sum() / d.groupby("area")["pop"].sum()
    a["msoa_name"] = a.msoa.map(names.set_index("msoa21cd").msoa21hclnm)
    a.to_parquet(work / "areas.parquet")
    print(a.drop(columns=["e", "n"]).describe(include="all").T.to_string())
    print("areas in more than one neighbourhood:", int((a.msoas > 1).sum()), "gaps", a.isna().sum().sum())
    print("smallest numbers of people aged 16 to 64:", np.sort(people.min(1))[:10])
    en = monthly.sum(0) / people.sum(0)[np.arange(monthly.shape[1]) // 12] * 100
    print("England, claimants in 100 people aged 16 to 64, each January, and the last months:", np.round(en[::12], 2), np.round(en[-14:], 2))
    r = monthly / people[:, np.arange(monthly.shape[1]) // 12] * 100
    step = np.abs(np.diff(r, axis=1)).mean(0)
    print("mean step between months, last 24:", np.round(step[-24:], 3))
    print("highest rates in 2025:", a.assign(r=r[:, 144:156].mean(1)).nlargest(8, "r")[["name", "msoa_name", "r"]].to_string())


if __name__ == "__main__":
    main()
