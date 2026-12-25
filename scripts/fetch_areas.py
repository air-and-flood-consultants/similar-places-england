"""Download the names, borders and look-up tables of small areas, the 2019 deprivation figures, the postcodes and the lists of places with a big scheme.

    python scripts/fetch_areas.py --raw <folder>

Nothing here needs an account or a key.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

ONS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{}/FeatureServer/0/query"
LOOKUPS = {
    "lsoa11_lsoa21": ("LSOA11_LSOA21_LAD22_EW_LU_v5", "LSOA11CD"),
    "lsoa21_town": ("LSOA21_BUA22_LAD22_RGN22_EW_LU_v2", "LSOA21CD"),
    "lsoa21_council": ("LSOA21_WD26_LAD26_EW_LU", "LSOA21CD"),
    "lsoa21_kind": ("LSOA21_RUC21_EW_LU", "LSOA21CD"),
}
FILES = {
    "msoa_names.csv": "https://houseofcommonslibrary.github.io/msoanames/MSOA-Names-2.3.csv",
    "iod2019.csv": "https://assets.publishing.service.gov.uk/media/5dc407b440f0b6379a7acc8d/File_7_-_All_IoD2019_Scores__Ranks__Deciles_and_Population_Denominators_3.csv",
    "onspd.zip": "https://www.arcgis.com/sharing/rest/content/items/c30935856807445cb57da840abf54b29/data",
}
GOV = "https://www.gov.uk/api/content/government/publications/"
SCHEMES = {
    "town_deals": "town-deals-full-list-of-101-offers/town-deals-full-list-of-101-offers",
    "pride_phase1": "pride-in-place-programme-phase-1-place-selection-methodology-note/pride-in-place-programme-phase-1-place-selection-methodology-note",
    "pride_phase2": "pride-in-place-programme-place-selection-methodology-note/pride-in-place-programme-phase-2-methodology-note",
    "pride_phase2_more": "pride-in-place-programme-phase-2-expansion-place-selection-methodology-note/pride-in-place-programme-phase-2-expansion-place-selection-methodology-note",
}


def ask(name: str, **q) -> dict:
    for wait in (2, 5, 15, 40, 0):
        try:
            d = requests.get(ONS.format(name), params={"where": "1=1", "outFields": "*", "f": "json", **q}, timeout=120).json()
            if "error" not in d:
                return d
        except (requests.RequestException, ValueError):
            pass
        time.sleep(wait)
    raise SystemExit(f"{name} did not answer")


def rows(name: str, order: str) -> pd.DataFrame:
    total = ask(name, returnCountOnly="true")["count"]
    page = lambda off: [f["attributes"] for f in ask(name, orderByFields=order, returnGeometry="false", resultOffset=off, resultRecordCount=2000)["features"]]  # noqa: E731
    step = len(page(0))
    with ThreadPoolExecutor(4) as ex:
        d = pd.DataFrame([r for p in ex.map(page, range(0, total, step)) for r in p])
    if len(d) != total:
        raise SystemExit(f"{name}: {len(d):,} rows came of {total:,}")
    return d


def outlines(raw: Path):
    """The simplest published outline of each small area of 2021."""
    name = "LSOA_2021_EW_BSC_V4_RUC"
    total = ask(name, returnCountOnly="true")["count"]
    page = lambda off: ask(name, outFields="LSOA21CD", orderByFields="LSOA21CD", outSR=27700, f="geojson", resultOffset=off, resultRecordCount=1000)["features"]  # noqa: E731
    with ThreadPoolExecutor(4) as ex:
        got = [f for p in ex.map(page, range(0, total, 1000)) for f in p]
    if len(got) != total:
        raise SystemExit(f"{name}: {len(got):,} outlines came of {total:,}")
    (raw / "lsoa21.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": got}))
    print("outlines", len(got), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, type=Path)
    raw = ap.parse_args().raw
    for f, (name, order) in LOOKUPS.items():
        if not (raw / f"{f}.parquet").exists():
            d = rows(name, order)
            d.to_parquet(raw / f"{f}.parquet")
            print(f, len(d), d.iloc[0].to_dict(), flush=True)
    for f, url in FILES.items():
        if not (raw / f).exists():
            with requests.get(url, timeout=600, stream=True) as r:
                r.raise_for_status()
                part = raw / (f + ".part")
                with part.open("wb") as o:
                    for b in r.iter_content(1 << 20):
                        o.write(b)
                part.rename(raw / f)
            print(f, (raw / f).stat().st_size, flush=True)
    for f, path in SCHEMES.items():
        r = requests.get(GOV + path, timeout=60)
        r.raise_for_status()
        (raw / f"{f}.html").write_text(r.json()["details"]["body"], encoding="utf-8")
        print(f, len(r.json()["details"]["body"]), flush=True)
    if not (raw / "lsoa21.geojson").exists():
        outlines(raw)


if __name__ == "__main__":
    main()
