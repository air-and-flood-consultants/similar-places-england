"""Download the claimant count and the population of every small area in England and Wales from Nomis. Nothing here needs an account or a key.

    python scripts/fetch_counts.py --raw <folder>

Until December 2025 the count is published for the small areas of the 2011 census, from January 2026 for those of the 2021 census. One file is kept
for each month, so a run that stopped can be started again.
"""

from __future__ import annotations

import argparse
import io
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

NOMIS = "https://www.nomisweb.co.uk/api/v01/dataset/{}.data.csv"
OLD, NEW = "TYPE298", "TYPE151"
"""Small areas (LSOA) of the 2011 and of the 2021 census, in Nomis's own numbering."""
LAST = "2026-11"
PAGE = 25_000


def ask(table: str, **q) -> pd.DataFrame:
    """All rows of one query, in pages of 25,000, which is the most Nomis gives without an account."""
    out, at = [], 0
    while True:
        for wait in (3, 10, 30, 90, None):
            try:
                r = requests.get(NOMIS.format(table), params={**q, "measures": 20100, "recordoffset": at, "recordlimit": PAGE}, timeout=300)
                if r.status_code == 200 and r.text.startswith('"'):
                    break
            except requests.RequestException:
                pass
            if wait is None:
                raise SystemExit(f"Nomis did not answer: {table} {q}")
            time.sleep(wait)
        d = pd.read_csv(io.StringIO(r.text))
        out.append(d)
        at += PAGE
        if len(d) < PAGE:
            return pd.concat(out, ignore_index=True)


def month(raw: Path, m: str):
    f = raw / "claimants" / f"{m}.parquet"
    if f.exists():
        return None
    kind = OLD if m < "2026-01" else NEW
    d = ask("NM_162_1", geography=kind, date=m, gender=0, age=0, measure=1, select="geography_code,obs_value").set_axis(["area", "claimants"], axis=1)
    if d.area.duplicated().any() or d.claimants.isna().any():
        raise SystemExit(f"{m}: {d.area.duplicated().sum()} areas twice, {d.claimants.isna().sum()} without a figure")
    d["claimants"] = d.claimants.astype("int32")
    d.to_parquet(f)
    return m, len(d), int(d.claimants.sum())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--first", default="2013-01", help="first month, so that parts can be fetched side by side")
    ap.add_argument("--last", default=LAST)
    o = ap.parse_args()
    raw = o.raw
    (raw / "claimants").mkdir(exist_ok=True)
    f = raw / "population.parquet"
    if not f.exists():
        years = range(2011, 2026)
        with ThreadPoolExecutor(3) as ex:
            p = pd.concat(ex.map(lambda y: ask("NM_2014_1", geography=NEW, date=y, gender=0, c_age=203, select="date,geography_code,obs_value"), years))
        p = p.set_axis(["year", "area", "people"], axis=1).pivot(index="area", columns="year", values="people")
        p.columns = [str(c) for c in p.columns]
        if p.isna().any().any():
            raise SystemExit("some areas have no population in some years")
        p.to_parquet(f)
        print("people aged 16 to 64:", p.shape, p.sum().astype(int).to_dict(), flush=True)
    months = list(pd.period_range(o.first, o.last, freq="M").astype(str))
    with ThreadPoolExecutor(4) as ex:
        for got in ex.map(lambda m: month(raw, m), months):
            if got:
                print(*got, flush=True)
    print(f"{len(list((raw / 'claimants').glob('*.parquet')))} months are there of {len(pd.period_range('2013-01', LAST, freq='M'))}")


if __name__ == "__main__":
    main()
