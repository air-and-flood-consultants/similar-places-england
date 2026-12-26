"""Answer the questions: has this area moved away from places like it, and how big would a change have to be to show?"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import tables
from .model import LIKE, Fit, like, limits, mix, nearest, products, products_of_groups, quarters_before, unlike

FIRST_START, LAST_YEAR = 2015, 2026
FEWEST, MOST = 1_000, 13_000
"""People aged 16 to 64. The made-up neighbourhoods in the test were about this big."""
PLACES, EVEN, REGION, POOR, COUNCIL = 50, 1.0, 1.0, 0.5, 1.0
NEAR, APART = 2_000, 5_000
STRENGTH, COUNCIL_FIT = 0.01, 10.0
STAYS = {1: (23, 36), 2: (10, 22), 3: (6, 16), 4: (4, 12)}
"""How much of a change in a whole council stays in the gap, in per cent, lowest and highest, by how many other neighbourhoods of the council
can be used. From scripts/few.py. With none all of it stays, and with more very little."""
LISTS = {"town_deal": "the Town Deals (from 2019)", "pride_town": "Pride in Place phase 1 (announced from 2023)", "pride_place": "Pride in Place phase 2 (announced from 2025)"}

MEASURE = "People claiming Universal Credit who are required to look for work, or Jobseeker's Allowance, in 100 residents aged 16 to 64"
NOT_PROOF = "This does not show why the area moved. A gap can come from a scheme, a new estate, a closed factory or a change at one jobcentre. It must not be read as a scheme that worked or failed."
CREDIT_YEARS = "Universal Credit reached jobcentres at different times between 2016 and 2018, and asks more people to look for work than the benefit before it. A gap in those years and after can come from that."
PANDEMIC_AFTER = "The count more than doubled in the pandemic, more in some places than in others. The limits for 2020 and after are wide for that reason."
PANDEMIC_BEFORE = "The years before the start include the pandemic, when the count more than doubled."
BELOW = "The comparison for this area comes out below nought in at least one year, which no real count can be. The area is too unlike the places it would be compared with, so there is no answer for this start year."
LAST = "The last year has the months January to November 2026 only, and uses the residents of mid-2025."


class CannotAnswer(ValueError):
    """The question cannot be answered. The message says why in plain words."""


@lru_cache(maxsize=1)
def _names():
    """The small areas by name, the neighbourhoods by "name" and by "name, council", and the names and councils in small letters.

    Names and councils can have commas of their own ("Holborn, St Giles & Bloomsbury South"; "Bristol, City of"), so a whole text is looked up and not split.
    """
    small, n = tables.small_areas(), tables.neighbourhoods()
    now = small[small.census == 2021]
    codes = {}
    for name, area in zip(now.name.str.lower(), now.area):
        codes.setdefault(name, int(area))
    names, councils, called = n.name.str.lower().str.replace(r"\s*,\s*", ", ", regex=True), n.council.str.lower(), {}
    for i, (name, council) in enumerate(zip(names, councils)):
        for key in {name, f"{name}, {council}"}:
            called.setdefault(key, []).append(i)
    return codes, called, names, councils


def _areas_of(token: str) -> list[int]:
    """The small areas behind one code, postcode or name."""
    s, small, n = " ".join(str(token).split()), tables.small_areas(), tables.neighbourhoods()
    up = s.upper().replace(" ", "")
    if re.fullmatch(r"[A-Z]\d{8}", up):
        if up[0] != "E":
            raise CannotAnswer(f"{up} is not in England. This tool covers England only.")
        if up.startswith("E01"):
            if up not in small.index:
                raise CannotAnswer(f"There is no small area with the code {up} in the census of 2011 or 2021. Please check the digits.")
            return [int(small.area[up])]
        if up.startswith("E02"):
            hit = np.flatnonzero(n.code == up)
            if len(hit) == 0:
                raise CannotAnswer(f"There is no neighbourhood with the code {up} in the census of 2021. Codes that were used only in 2011 are not known here.")
            return np.flatnonzero(tables.world().msoa == hit[0]).tolist()
        raise CannotAnswer(f"{up} is a code for a ward, a council or something else. Please give small areas (codes that start with E01) or neighbourhoods (E02).")
    if re.fullmatch(r"[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}", up):
        got = tables.postcode(up)
        if got is None:
            raise CannotAnswer(f"{s} is not a postcode in use in England in November 2026.")
        return [got]
    if re.fullmatch(r"[A-Z]{1,2}\d[A-Z\d]?(\d)?", up):
        raise CannotAnswer(f"{s} looks like part of a postcode. That covers thousands of homes. Please give full postcodes, such as LN6 0EY.")
    low = re.sub(r"\s*,\s*", ", ", s.lower()).strip(", ")
    codes, called, names, councils = _names()
    if low in codes:
        return [codes[low]]
    hit = called.get(low, [])
    if len(hit) > 1:
        some = "; ".join(f"{n.name[i]}, {n.council[i]}" for i in hit[:8])
        raise CannotAnswer(f'"{s}" is the name of {len(hit)} neighbourhoods. Please add the council: {some}{" and more" if len(hit) > 8 else ""}.')
    if len(hit) == 1:
        return np.flatnonzero(tables.world().msoa == hit[0]).tolist()
    if low in {c.lower() for c in n.council}:
        raise CannotAnswer(f"{s} is a whole council. This tool is for neighbourhoods. Type: similar-places find \"{s}\" to see their names.")
    parts, close = low.split(", "), np.zeros(len(n), bool)
    for k in range(1, len(parts) + 1):  # any of the commas may stand between the name and the council
        name, council = ", ".join(parts[:k]), ", ".join(parts[k:])
        if len(name) > 2:
            close |= (names.str.contains(name, regex=False) & councils.str.contains(council, regex=False)).to_numpy()
    near = n[close]
    some = "; ".join(f"{a}, {b}" for a, b in zip(near.name[:8], near.council[:8]))
    raise CannotAnswer(f'No neighbourhood, small area or postcode in England is called "{s}".' + (f" Did you mean: {some}?" if some else " Neighbourhoods go by the names of the House of Commons Library."))


def find(council: str) -> list[dict]:
    """The neighbourhoods of a council, or those with a word in their name."""
    n, w = tables.neighbourhoods(), tables.world()
    q = " ".join(str(council).split()).lower()
    hit = np.flatnonzero(n.council.str.lower() == q)
    if len(hit) == 0 and len(q) > 2:
        hit = np.flatnonzero(n.name.str.lower().str.contains(q, regex=False) | n.council.str.lower().str.contains(q, regex=False))
    if len(hit) == 0:
        raise CannotAnswer(f'No council or neighbourhood in England has "{council}" in its name.')
    if len(hit) > 700:
        raise CannotAnswer(f'"{council}" is in the names of {len(hit)} neighbourhoods. Please give more of the name.')
    q = quarters_before(LAST_YEAR)
    code = tables.small_areas().query("census == 2021")
    return [{"name": n.name[i], "council": n.council[i], "code": n.code[i], "small_areas": sorted(code.index[code.area.isin(np.flatnonzero(w.msoa == i))]), "people_16_to_64": int(w.m_pop[i, -1]), "claimants_in_100_in_2026": round(float((w.m_rate[i, q:] * w.months[q:]).sum() / w.months[q:].sum()), 1)} for i in hit]


def inside(path: str | Path) -> list[int]:
    """The small areas whose middle is inside a drawn border: a GeoJSON file in latitude and longitude."""
    try:
        g = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as e:
        raise CannotAnswer(f"Could not read {path}: {e.strerror or e}.") from e
    except ValueError as e:
        raise CannotAnswer(f"{path} is not a GeoJSON file.") from e
    try:
        shapes = [f.get("geometry") or {} for f in g.get("features", [])] if g.get("type") == "FeatureCollection" else [g.get("geometry") or {}] if g.get("type") == "Feature" else [g]
        rings = [[(float(c[0]), float(c[1])) for c in r] for s in shapes for p in ({"Polygon": [s.get("coordinates")], "MultiPolygon": s.get("coordinates")}.get(s.get("type")) or []) for r in p]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:  # a list where an object should be, a word where a number should be
        raise CannotAnswer(f"{path} is not a GeoJSON file, or a part of it is broken. Please save the border again.") from e
    rings = [r for r in rings if r]
    if not rings:
        raise CannotAnswer(f"There is no border in {path}. It needs a polygon, not points or lines.")
    if not all(np.isfinite(c).all() for r in rings for c in r) or max(abs(v) for r in rings for c in r for v in c) > 180:
        raise CannotAnswer(f"The numbers in {path} are not latitude and longitude. Please save the border again as GeoJSON in WGS 84 (EPSG:4326).")
    from pyproj import Transformer

    t = Transformer.from_crs(4326, 27700, always_xy=True)
    a = tables.areas()
    e, n = a.e.to_numpy(float), a.n.to_numpy(float)
    odd = np.zeros(len(a), bool)
    for r in rings:
        x, y = t.transform([c[0] for c in r], [c[1] for c in r])
        x, y = np.asarray(x), np.asarray(y)
        x2, y2 = np.roll(x, -1), np.roll(y, -1)
        for i in range(len(x)):
            if y[i] != y2[i]:
                cross = (y[i] > n) != (y2[i] > n)
                odd ^= cross & (e < x[i] + (n - y[i]) * (x2[i] - x[i]) / (y2[i] - y[i]))
    got = np.flatnonzero(odd).tolist()
    if not got:
        raise CannotAnswer(f"No small census area in England has its middle inside the border in {path}. The area may be too small, or not in England.")
    return got


def _pick(places, boundary=None) -> list[int]:
    places = [places] if isinstance(places, str) else list(places or [])
    got = inside(boundary) if boundary else []
    for p in places:
        got += _areas_of(p)
    if not got:
        raise CannotAnswer("Please name at least one small area, neighbourhood or postcode, or give a drawn border.")
    return sorted(set(got))


def _year(start) -> int:
    try:
        s = int(start)
    except (TypeError, ValueError):
        raise CannotAnswer(f'"{start}" is not a year.') from None
    if not FIRST_START <= s <= LAST_YEAR:
        raise CannotAnswer(f"The start year has to be from {FIRST_START} to {LAST_YEAR}. The count for small areas begins in 2013, and two years are needed before the start.")
    return s


@lru_cache(maxsize=4)
def _fit(t: int) -> Fit:
    """The sums of the straight-line fit for one start, over all neighbourhoods that may be used."""
    w = tables.world()
    x = np.hstack([w.m_rate[:, :t], np.eye(9)[w.m_region] * 3, w.m_imd[:, None] / 10, np.eye(len(w.councils))[w.m_council] * COUNCIL_FIT])
    return Fit(x, w.m_rate[:, t:], w.may, STRENGTH)


class Area:
    """A set of small areas: its own line, and what it is like."""

    def __init__(self, i: list[int]):
        w, a = tables.world(), tables.areas()
        self.i = np.asarray(i)
        self.claim, self.pop = w.claim[self.i].sum(0), w.pop[self.i].sum(0)
        self.rate = self.claim / self.pop * 100
        p = w.pop[self.i, 0]
        self.rows = a.iloc[self.i]
        by = self.rows.assign(p=p).groupby("council").p.sum().sort_values(ascending=False)
        self.councils = by.index.tolist()
        self.council = w.councils.index(self.councils[0])
        self.region = w.regions.index(self.rows.region[self.rows.council == self.councils[0]].iloc[0])
        self.imd = float((self.rows.imd * p).sum() / p.sum())
        self.xy = np.array([(self.rows.e * p).sum(), (self.rows.n * p).sum()]) / p.sum()
        self.msoas = np.unique(w.msoa[self.i])


def _out(area: Area) -> np.ndarray:
    """True for the neighbourhoods that stay out of the comparison: listed ones, the area's own and those close to it."""
    w = tables.world()
    out = ~w.may
    out[area.msoas] = True
    return out | (((w.m_xy - area.xy) ** 2).sum(1) <= NEAR**2)


def others(area: Area) -> int:
    """How many other neighbourhoods of the area's council can be used."""
    return int((~_out(area) & (tables.world().m_council == area.council)).sum())


def comparison(area: Area, start: int):
    """The comparison line after the start year, the places in it and their weights.

    The places in ``_out`` have no part in it: not among the 50 places, and not in what the straight-line fit learns from.
    """
    w, t = tables.world(), quarters_before(start)
    banned = _out(area)
    own = area.rate[None, :t]
    d = unlike(own, w.m_rate[:, :t])[0] + REGION**2 * (w.m_region != area.region) + COUNCIL**2 * (w.m_council != area.council) + ((area.imd - w.m_imd) / 10 * POOR) ** 2
    i = nearest(np.where(banned, np.inf, d)[None], PLACES)
    e = (w.m_imd[i] - area.imd) / 10 * POOR
    gram = products(w.m_rate[i, :t], own) + e[:, :, None] * e[:, None, :]
    gram += products_of_groups(w.m_region[i], np.array([area.region]), REGION) + products_of_groups(w.m_council[i], np.array([area.council]), COUNCIL)
    x = mix(gram, EVEN)[0]
    fit = _fit(t)
    learned = fit.without(np.flatnonzero(banned))
    mx, my, b = learned
    q = np.concatenate([area.rate[:t], np.eye(9)[area.region] * 3, [area.imd / 10], np.eye(len(w.councils))[area.council] * COUNCIL_FIT])
    return my + (q - mx) @ b + x @ fit.left(i[0], learned), i[0], x


def _years(line: np.ndarray, start: int) -> np.ndarray:
    """Means of the quarters of each year, as in the test."""
    return np.array([line[k : k + 4].mean() for k in range(0, len(line), 4)])


def _two(x) -> float:
    """Two decimals. Plain Python rounding, because numpy's differs on some halves and the page has to say the same."""
    return round(float(x), 2) + 0.0  # no minus nought


def _check_size(size: float, start: int):
    if size < FEWEST:
        raise CannotAnswer(f"Only {size:,.0f} people aged 16 to 64 lived there in {start - 1}. The test had no neighbourhoods under {FEWEST:,}, and in such small places the count jumps about. Please add a small area next to it.")
    if size > MOST:
        raise CannotAnswer(f"{size:,.0f} people aged 16 to 64 lived there in {start - 1}. The test had hardly any neighbourhoods over {MOST:,}. Please choose a smaller area.")


def _name(area: Area) -> str:
    n, w = tables.neighbourhoods(), tables.world()
    share = [(np.isin(area.i, np.flatnonzero(w.msoa == m)).sum() / (w.msoa == m).sum(), m) for m in area.msoas]
    parts = [n.name[m] + ("" if s == 1 else " (part)") for s, m in sorted(share, key=lambda x: (-x[0], x[1]))]
    return ", ".join(parts[:4]) + (f" and {len(parts) - 4} more" if len(parts) > 4 else "")


def _notes(area: Area, start: int, level: float, same_council: float) -> list[str]:
    g, w, small = tables.how_good(), tables.world(), tables.small_areas()
    main, listed = g["limit"]["main"]["under"], [k for k in LISTS if area.rows[k].any()]
    out = [NOT_PROOF]
    if listed:
        out.append(f"All or part of this area is on the list of {' and '.join(LISTS[k] for k in listed)}.")
    if listed or level > g["limit"]["thirds"]["level"][1]:
        out.append(f"In places with many claimants the limit is a little too low. It was built so that 90% of neighbourhoods stay under it. In the test {main:.0%} did, {g['limit']['by_level']['high']['under']:.0%} of the third with the most claimants, and {g['pride_places']['under']:.0%} of the Pride in Place neighbourhoods before any of that money came. Do not lean on a gap that is only just over.")
    else:
        out.append(f"The limit was built so that 90% of neighbourhoods stay under it. In the test {main:.0%} did.")
    out.append(f"With three years to look at, {g['limit']['crossed_once_in_three_years']:.0%} of made-up neighbourhoods went over the limit at least once, and {g['limit']['crossed_last_two_years_same_side']:.0%} did so in both of the last two years on the same side. One year over the limit says little.")
    free = others(area)
    if free > max(STAYS):
        where = f"By weight, {same_council:.0%} of the places in the comparison are in the same council, at least 2 km away, and the" if round(100 * same_council) else "Almost none of the places in the comparison are in the same council, but the"
        out.append(f"{where} straight-line fit learns from {free} other neighbourhoods of the council. In the test, almost all of a change that touched a whole council was usually taken out of the gap. So the gap shows how this area moved beside its council and places like it, and not what happened to the council as a whole.")
    elif free:
        out.append(f"Only {free} other neighbourhood{'' if free == 1 else 's'} in {area.councils[0]} could be used. Any others are on a list of schemes, share ground with this area or are within 2 km of it. So a part of a change that touched the whole council, such as one at its jobcentre, stays in the gap: between {STAYS[free][0]}% and {STAYS[free][1]}% of it where we checked this. Look at what happened in the rest of the council too.")
    else:
        out.append(f"No other neighbourhood in {area.councils[0]} could be used: each one is on a list of schemes, shares ground with this area or is within 2 km of it. So nothing in the comparison comes from the same council, and a change that touched the whole council, such as one at its jobcentre, stays in the gap.")
    if start <= 2018:
        out.append(CREDIT_YEARS)
    out.append(PANDEMIC_AFTER if start <= 2020 else PANDEMIC_BEFORE)
    now, then = area.pop[-1], area.pop[quarters_before(start) - 1]
    if abs(now / then - 1) > 0.15:
        out.append(f"The number of residents aged 16 to 64 changed by {now / then - 1:+.0%} since {start - 1}. New homes, a hall of residence or a new estimate can move the figure for claimants in 100 residents without any change for the people who were there.")
    if len(area.councils) > 1:
        out.append(f"The area is in {len(area.councils)} councils. It is compared as part of {area.councils[0]}. The test had only neighbourhoods inside one council.")
    xy = area.rows[["e", "n"]].to_numpy(float)
    close = ((xy[:, None] - xy[None]) ** 2).sum(2) <= APART**2
    reached = close[0]
    for _ in xy:  # walk from the first small area to all that steps of 5 km can reach
        reached = close[reached].any(0)
    if not reached.all():
        out.append("The small areas are in pieces over 5 km apart. The test had only neighbourhoods in one piece.")
    joined = small[(small.census == 2021) & small.area.isin(area.i)].area.value_counts()
    if (joined > 1).any():
        out.append(f"The census of 2021 split or redrew some small areas. {int((joined > 1).sum())} here {'is' if (joined > 1).sum() == 1 else 'are'} made of several pieces put back together, so that the border is the same in all years.")
    return out + [LAST]


def compare(places=None, start=2023, boundary=None) -> dict:
    """The area's claimant count beside a line made from places that were like it before ``start``, year by year, and how big a gap has to be.

    ``places`` is a list of small areas (E01...), neighbourhoods (E02... or their names) or full postcodes, and ``boundary`` a GeoJSON file.
    """
    s = _year(start)
    area, w, n, m = Area(_pick(places, boundary)), tables.world(), tables.neighbourhoods(), tables.made_up()
    t = quarters_before(s)
    level, size = float(area.rate[t - 4 : t].mean()), float(area.pop[t - 1])
    _check_size(size, s)
    line, i, x = comparison(area, s)
    k, cols = s - FIRST_START, [j for j, (a, _) in enumerate(m["of"]) if a == s]
    lv, sz, gaps = m["level"][:, k], m["size"][:, k], m["gap"][:, cols]
    if level > lv.max() or level < lv.min():
        raise CannotAnswer(f"In {s - 1} there were {level:.1f} claimants in 100 residents here. No made-up neighbourhood in the test had so {'many' if level > lv.max() else 'few'}, so there is nothing to say how big a gap has to be.")
    lim = limits([level], [size], lv, sz, gaps)[0]
    near = np.abs(gaps[like([level], [size], lv, sz)[0]])
    own, other = _years(area.rate[t:], s), _years(line, s)
    if other.min() < 0:
        raise CannotAnswer(BELOW)
    years = []
    for j, year in enumerate(range(s, LAST_YEAR + 1)):
        g = own[j] - other[j]
        years.append({"year": year, "months": 11 if year == LAST_YEAR else 12, "area": _two(own[j]), "comparison": _two(other[j]), "gap": _two(g), "limit": _two(lim[j]), "over_the_limit": abs(_two(g)) > _two(lim[j]), "gap_in_claimants": int(round(g / 100 * area.pop[t + 4 * j])), "made_up_with_a_gap_as_large": int((near[:, j] >= abs(g)).sum()), "made_up": LIKE})
    order = np.argsort(-x, kind="stable")
    similar = [{"name": n.name[i[j]], "council": n.council[i[j]], "code": n.code[i[j]], "weight": round(float(x[j]), 3), "before": round(float(w.m_rate[i[j], t - 4 : t].mean()), 2), "last_full_year": round(float(w.m_rate[i[j], -8:-4].mean()), 2)} for j in order if x[j] >= 0.01]
    same = float(x[w.m_council[i] == area.council].sum())
    before = x @ w.m_rate[i, :t]
    before = before + level - before[-4:].mean()
    return {
        "place": {"name": _name(area), "councils": area.councils, "small_areas": len(area.i), "people_16_to_64": int(round(size)), "people_in_year": s - 1},
        "measure": MEASURE, "start": s, "before": {"year": s - 1, "area": round(level, 2)},
        "finding": _finding(years, s), "years": years, "similar_places": similar, "weight_in_same_council": round(same, 2), "places_used": PLACES,
        "read_this": _notes(area, s, level, same),
        "how_good": {"mean_gap_where_nothing_special_is_known": tables.how_good()["main"]["tool"], "with_the_average_of_the_same_region_and_deprivation_tenth": tables.how_good()["main"]["region_tenth"], "with_a_straight_line_fit_that_names_no_places": tables.how_good()["main"]["fit"], "tested_on": "3,000 made-up neighbourhoods in 148 councils held back from every choice, start year 2023, years 2023 to 2025"},
        "quarters": {"first": "2013 quarter 1", "area": np.round(area.rate, 3).tolist(), "comparison": np.round(np.maximum(np.concatenate([before, line]), 0), 3).tolist(), "start_at": t},
    }


def _finding(years: list[dict], s: int) -> str:
    full = [y for y in years if y["months"] == 12] or years
    y = full[-1]
    over = [z for z in full if z["over_the_limit"]]
    when = f"In {y['year']}" + ("" if y["months"] == 12 else " (January to November)")
    side = "the same as" if y["gap"] == 0 else f"{abs(y['gap']):.2f} points {'below' if y['gap'] < 0 else 'above'}"
    text = f"{when} the area had {y['area']:.2f} claimants in 100 residents aged 16 to 64. That is {side} the comparison line, or about {abs(y['gap_in_claimants']):,} people. A gap has to be over {y['limit']:.2f} points before it is larger than what nine in ten made-up neighbourhoods like it had with no known scheme. "
    if y["over_the_limit"]:
        two = len(full) > 1 and full[-2]["over_the_limit"] and full[-2]["gap"] * y["gap"] > 0
        text += f"This gap is larger. Only {y['made_up_with_a_gap_as_large']} of {y['made_up']} had one as large. " + ("The year before was over the limit on the same side too." if two else "The year before was not over it on the same side, so wait for another year." if len(full) > 1 else "It is the first year, so wait for another one.")
    else:
        text += f"This gap is not. {y['made_up_with_a_gap_as_large']} of {y['made_up']} had one as large, so the area cannot be told apart from what happens anyway."
        if over:
            text += f" It was over the limit in {', '.join(str(z['year']) for z in over)}."
    return text


def everywhere() -> dict:
    """For every neighbourhood of the ONS: claimants in 100 residents, and the limit in each of the first three years for a start in 2023.

    No limit (not a number) where the test had nothing like it.
    """
    w, m = tables.world(), tables.made_up()
    k, cols = 2023 - FIRST_START, [m["of"].index((2023, y)) for y in (2023, 2024, 2025)]
    level, size = w.m_rate[:, -4:].mean(1), w.m_pop[:, -1]
    v = limits(level, size, m["level"][:, k], m["size"][:, k], m["gap"][:, cols])
    v[(size < FEWEST) | (size > MOST) | (level > m["level"][:, -1].max())] = np.nan
    return {"level": level, "size": size, "in_2025": w.m_rate[:, -8:-4].mean(1), "limits": v}


def plan(places=None, boundary=None) -> dict:
    """Before a scheme starts: how far the area would have to move away from its comparison before that says anything."""
    area, m = Area(_pick(places, boundary)), tables.made_up()
    level, size = float(area.rate[-4:].mean()), float(area.pop[-1])
    _check_size(size, LAST_YEAR + 1)
    by = {}
    for s in range(FIRST_START, LAST_YEAR):
        k, cols = s - FIRST_START, [j for j, (a, y) in enumerate(m["of"]) if a == s and y < LAST_YEAR]
        by[s] = limits([level], [size], m["level"][:, k], m["size"][:, k], m["gap"][:, cols])[0]
    if level > m["level"][:, -1].max():
        raise CannotAnswer(f"There are {level:.1f} claimants in 100 residents here now. No made-up neighbourhood in the test had so many, so there is nothing to say how big a change has to be.")
    out = []
    for j in range(3):
        v = {s: float(x[j]) for s, x in by.items() if len(x) > j}
        low, high = min(v, key=v.get), max(v, key=v.get)
        out.append({"year_of_the_scheme": j + 1, "limit": _two(v[2023]), "claimants": int(round(v[2023] / 100 * size)), "share_of_claimants_now": _two(v[2023] / level), "lowest": _two(v[low]), "lowest_start": low, "highest": _two(v[high]), "highest_start": high})
    y, high = out[-1], area.rows.listed.any() or level > tables.how_good()["limit"]["thirds"]["level"][1]
    g = tables.how_good()
    return {
        "place": {"name": _name(area), "councils": area.councils, "small_areas": len(area.i), "people_16_to_64": int(round(size))},
        "measure": MEASURE, "now": round(level, 2), "claimants_now": int(round(area.claim[-4:].mean())),
        "finding": f"In its third year the count would have to be over {y['limit']:.2f} points away from the comparison line, about {y['claimants']:,} people or {y['share_of_claimants_now']:.0%} of the claimants now, before the gap is larger than what nine in ten made-up neighbourhoods like it had with no known scheme. That is for a start in 2023. Over all start years it ran from {y['lowest']:.2f} (start in {y['lowest_start']}) to {y['highest']:.2f} (start in {y['highest_start']}).",
        "years": out,
        "read_this": [
            "The limits come from past years. The next ones may be calmer or rougher.",
            f"It was built so that 90% of neighbourhoods stay under it. In the test {g['limit']['main']['under']:.0%} did" + (f", and {g['pride_places']['under']:.0%} of the Pride in Place neighbourhoods. For a place with this many claimants, plan for a larger change." if high else "."),
            "If a scheme is likely to help fewer people than this, the claimant count will not show it. Count the people it reached instead.",
            NOT_PROOF,
        ],
    }
