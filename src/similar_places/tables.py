"""Load the published tables."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd


@lru_cache(maxsize=1)
def folder() -> Path:
    here = Path(__file__).resolve()
    for d in (here.parent / "data", here.parents[2] / "data"):
        if (d / "counts.npz").exists():
            return d
    raise FileNotFoundError("the data folder is missing; run scripts/build_data.py")


@lru_cache(maxsize=1)
def areas() -> pd.DataFrame:
    """The 32,744 small areas with one border from 2013 to 2026."""
    d = pd.read_csv(folder() / "areas.csv.gz")
    d["listed"] = d[["town_deal", "pride_town", "pride_place"]].any(axis=1)
    return d


@lru_cache(maxsize=1)
def neighbourhoods() -> pd.DataFrame:
    """The neighbourhoods of the ONS (MSOA) with the names of the House of Commons Library."""
    return pd.read_csv(folder() / "neighbourhoods.csv.gz", keep_default_na=False)


@lru_cache(maxsize=1)
def small_areas() -> pd.DataFrame:
    """The codes of 2021 and the older ones of 2011, with the number of our area."""
    return pd.read_csv(folder() / "small_areas.csv.gz", keep_default_na=False).set_index("code")


@lru_cache(maxsize=1)
def how_good() -> dict:
    """The scores of the test. Written by scripts/evaluate.py."""
    return json.loads((folder() / "how_good.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def made_up() -> dict:
    """The made-up neighbourhoods: level and size at each start year (columns from 2015), and the gap for each start year and year after it."""
    z = np.load(folder() / "made_up.npz")
    return {"level": z["level"] / 1000, "size": z["size"].astype(float), "gap": z["gap"] / 1000, "of": [tuple(x) for x in z["of"].tolist()]}


class World:
    """The counts, and the neighbourhoods that may be used for comparison."""

    def __init__(self):
        z = np.load(folder() / "counts.npz")
        self.months = z["months"].astype(int)
        self.claim = np.cumsum(z["fives"].astype(np.int64), axis=1) * 5 / self.months
        people = np.cumsum(z["people"].astype(np.int64), axis=1).astype(float)
        self.quarters = self.claim.shape[1]
        self.pop = people[:, np.arange(self.quarters) // 4]
        a, n = areas(), neighbourhoods()
        i, m = a.neighbourhood.to_numpy(), len(n)
        self.msoa = i
        add = lambda x: np.column_stack([np.bincount(i, c, m) for c in x.T])  # noqa: E731
        self.m_pop = add(self.pop)
        self.m_rate = add(self.claim) / self.m_pop * 100
        w = self.pop[:, 0]
        mean = lambda x: np.bincount(i, x * w, m) / np.bincount(i, w, m)  # noqa: E731
        self.m_xy = np.column_stack([mean(a.e.to_numpy(float)), mean(a.n.to_numpy(float))])
        self.m_imd = mean(a.imd.to_numpy())
        self.may = np.bincount(i, a.listed, m) == 0
        self.councils, self.regions = sorted(a.council.unique()), sorted(a.region.unique())
        self.m_council = pd.Index(self.councils).get_indexer(n.council)
        self.m_region = pd.Index(self.regions).get_indexer(n.region)


@lru_cache(maxsize=1)
def world() -> World:
    return World()


@lru_cache(maxsize=1)
def _postcodes() -> dict:
    z = np.load(folder() / "postcodes.npz")
    return {"front": {k: i for i, k in enumerate(z["front"].tolist())}, "code": np.cumsum(z["step"].astype(np.int64)), "area": np.cumsum(z["area"].astype(np.int64))}


FULL = re.compile(r"([A-Z]{1,2}\d[A-Z\d]?)(\d)([A-Z])([A-Z])")


def postcode(text: str) -> int | None:
    """The small area of a full postcode in use in England, or None."""
    m, p = FULL.fullmatch(re.sub(r"\s", "", str(text)).upper()), _postcodes()
    if not m or m[1] not in p["front"]:
        return None
    want = p["front"][m[1]] * 6760 + int(m[2]) * 676 + (ord(m[3]) - 65) * 26 + ord(m[4]) - 65
    i = int(np.searchsorted(p["code"], want))
    return int(p["area"][i]) if i < len(p["code"]) and p["code"][i] == want else None
