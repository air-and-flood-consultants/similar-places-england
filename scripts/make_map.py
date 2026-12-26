"""Write docs/index.html, the demo page.

    python scripts/make_map.py

The page holds the same tables as the tool and does the same sums in the reader's browser. scripts/page.js holds them.
"""

from __future__ import annotations

import base64
import gzip
import html
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from page import SEQUENTIAL, bars, legend, render, table # noqa: E402
from similar_places import note, tables, tool  # noqa: E402
from similar_places.model import LIKE  # noqa: E402

STYLE = """<style>.pick select{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:#fff;max-width:100%}.pick{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;max-width:none}.pick label{max-width:100%}
#save{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:#fff;cursor:pointer;margin-top:12px}h3{font-size:16px;margin:20px 0 6px}.small{font-size:14px;color:var(--ink2)}ul.small{padding-left:20px;margin:10px 0}ul.small li{margin:5px 0}
.big{font-size:20px;margin:0 0 6px}.note{border-left:4px solid var(--s2);padding:2px 0 2px 12px;margin:0 0 12px}details{margin:10px 0}summary{cursor:pointer;color:#1757ac;font-size:14px}#answer p{max-width:90ch}.narrow{display:none}
@media(max-width:600px){.wide{display:none}.narrow{display:block}.pick select{width:100%!important}.pick label{width:100%}th,td{padding:7px 5px!important;font-size:12px;white-space:normal!important}.bar{grid-template-columns:1fr 54px!important}.bar span{grid-column:1/-1}}</style>"""
EXAMPLES = ["Hebden Bridge | Calderdale | 2023", "Hebden Bridge | Calderdale", "Camden Town & Mornington Crescent | Camden | 2020"]
"""Well-known places. The years are examples and not the start of any scheme there."""


def pack() -> tuple[str, list[int], np.ndarray, np.ndarray]:
    """The tables as one squeezed block. The time stamp is left out so that the same tables give the same page."""
    from pyproj import Transformer

    a, z, m = tables.areas(), np.load(tables.folder() / "counts.npz"), np.load(tables.folder() / "made_up.npz")
    lon, lat = Transformer.from_crs(27700, 4326, always_xy=True).transform(a.e.to_numpy(), a.n.to_numpy())
    councils, regions = tables.world().councils, tables.world().regions
    at = lambda names, x: np.array([names.index(v) for v in x])  # noqa: E731
    s = tables.small_areas()
    s = s[s.census == 2021]
    ints = [z["people"], (a.imd * 1000).round(), a.e, a.n, np.round(lat * 1e5), np.round(lon * 1e5), s.index.str[2:].astype(int)]
    flags = a.town_deal + 2 * a.pride_town + 4 * a.pride_place
    parts = [np.asarray(x).astype("<i4") for x in ints] + [z["fives"].astype("<i2"), np.diff(s.area.to_numpy(), prepend=0).astype("<i2"), a.neighbourhood.to_numpy().astype("<u2"), at(councils, a.council).astype("<u2"), m["level"].astype("<u2"), m["size"].astype("<u2"), m["gap"].astype("<i2"), at(regions, a.region).astype("u1"), flags.to_numpy().astype("u1")]
    return base64.b64encode(gzip.compress(b"".join(x.tobytes() for x in parts), 9, mtime=0)).decode(), [len(a), z["fives"].shape[1], z["people"].shape[1], len(m["level"]), len(s)], lat, lon


def limit_chart(m: dict, wide: int, high: int, name: str) -> str:
    """How the limit grows with the years since the start, for a few start years. Drawn twice: wide, and narrow with the same size of letters for a phone."""
    at, right = m["example_limits"]["4"], 100 if name == "wide" else 10
    lines = {"2016": "#84b9f3", "2019": "#f47230", "2021": "#00906f", "2023": "#0e3d7e"}
    x, y = lambda k: 36 + (wide - 36 - right) * k / 9, lambda v: high - 40 - (high - 62) * v / 2  # noqa: E731
    g = "".join(f'<line x1="36" x2="{wide - right}" y1="{y(v)}" y2="{y(v)}" stroke="#e3e5e8"/><text x="30" y="{y(v) + 4}" text-anchor="end">{v:g}</text>' for v in (0, 0.5, 1, 1.5, 2))
    g += "".join(f'<text x="{x(k)}" y="{high - 20}" text-anchor="middle">{k + 1}</text>' for k in range(10)) + f'<text x="{x(4.5)}" y="{high - 3}" text-anchor="middle">year of the scheme</text>'
    for s, c in lines.items():
        v = [p for yr, p in at[s].items() if int(yr) <= 2025]
        g += f'<polyline points="{" ".join(f"{x(k):.1f},{y(p):.1f}" for k, p in enumerate(v))}" fill="none" stroke="{c}" stroke-width="2.5"/>' + "".join(f'<circle cx="{x(k):.1f}" cy="{y(p):.1f}" r="3.5" fill="{c}"/>' for k, p in enumerate(v)) + (f'<text x="{x(len(v) - 1) + 9:.1f}" y="{y(v[-1]) + 4:.1f}" fill="{c}" style="font-weight:600">start in {s}</text>' if name == "wide" else "")
    return f'<div class="bars {name}"><svg viewBox="0 0 {wide} {high}" role="img" aria-label="Line chart: the gap that nine in ten made-up neighbourhoods stayed under, by years since the start, for starts in 2016, 2019, 2021 and 2023." style="width:100%;font:13px system-ui,sans-serif;fill:#5c5c5c">{g}</svg>{"" if name == "wide" else legend([(c, f"start in {s}") for s, c in lines.items()])}</div>'


def main():
    m, w, n = json.loads((ROOT / "results/metrics.json").read_text()), tables.world(), tables.neighbourhoods()
    v = tool.everywhere()
    block, size, lat, lon = pack()
    p0 = w.pop[:, 0]
    mid = lambda x: np.bincount(w.msoa, x * p0) / np.bincount(w.msoa, p0)  # noqa: E731
    la, lo = mid(lat), mid(lon)
    places = [[n.name[i], int(w.m_council[i]), int(w.m_region[i]), round(la[i], 5), round(lo[i], 5), None if np.isnan(v["limits"][i, 2]) else round(float(v["limits"][i, 2]), 2), round(float(v["in_2025"][i]), 1)] for i in range(len(n))]
    words = {
        "not_proof": tool.NOT_PROOF, "below": tool.BELOW, "last": tool.LAST, "caution": note.CAUTION, "credit": tool.CREDIT_YEARS, "pandemic_after": tool.PANDEMIC_AFTER, "pandemic_before": tool.PANDEMIC_BEFORE,
    }
    js = (ROOT / "scripts/page.js").read_text(encoding="utf-8")
    fill = {"ramp": SEQUENTIAL, "fewest": tool.FEWEST, "most": tool.MOST, "first_start": tool.FIRST_START, "last": tool.LAST_YEAR, "lists": list(tool.LISTS.values()), "words": words, "like": LIKE, "stays": tool.STAYS, "strength": tool.STRENGTH, "even": tool.EVEN, "near": tool.NEAR, "apart": tool.APART, "council_fit": tool.COUNCIL_FIT, "region": tool.REGION, "council": tool.COUNCIL, "poor": tool.POOR, "places": tool.PLACES}
    for key, value in fill.items():
        js = js.replace(f"%%{key}%%", json.dumps(value, ensure_ascii=False))
    if "%%" in js:
        raise SystemExit("a word in page.js was not filled in: " + js[js.index("%%"):][:40])

    main_, lim, e, pride = m["main"], m["limit"], m["england"], m["pride_places"]
    names = {"england": "England's change", "path_only": "Same past path, nothing else", "region_tenth": "Same region and deprivation tenth", "no_path": "Same council and as deprived", "mix": "Places most like it, not put right", "council": "Rest of the council", "fit": "Straight-line fit, no places", "tool": "This tool"}
    order = sorted(names, key=lambda k: (-main_["methods"][k]["mean"], names[k]))
    opt = lambda x: "".join(f'<option value="{html.escape(str(c))}">{html.escape(str(c))}</option>' for c in x)  # noqa: E731
    since, spread, near = m["years_since"], m["spread_of_the_third_year_limit"]["places_2023_tenths"], main_["against"]["council"]
    line = main_["against"]["fit"]
    row = lambda name, d: [name, f"{d['under']:.0%}", f"{d['range'][0]:.0%} to {d['range'][1]:.0%}", f"{d['middle_limit']:.2f}"]  # noqa: E731
    page = render(
        title="Has our neighbourhood moved away from places like it?",
        lede="Choose a neighbourhood in England and the first year of a scheme. The page sets its claimant count beside a line made from places that were like it before that year, and says how big a gap has to be before it is larger than what happens anyway. "
        "<b>It does not show why a place moved, and it cannot say that a scheme worked or failed.</b> Leave the year out to see how big a change would have to be."
        f'</p>{STYLE}<div class="lede pick"><label>Council: <select id="go" style="width:210px" disabled><option value="">choose</option>{opt(w.councils)}</select></label><label>Neighbourhood: <select id="place" style="width:230px" disabled><option value="">choose</option></select></label>'
        f'<label>First year of the scheme: <select id="start" disabled><option value="">not started</option>{opt(range(tool.FIRST_START, tool.LAST_YEAR + 1))}</select></label></div>'
        f'<div class="lede pick"><label>Map: <select id="layer" disabled><option value="limit">how far the count has to move</option><option value="rate">claimants in 2025</option><option value="like">places in the comparison</option></select></label><label>Or an example: <select id="example" disabled><option value="">choose</option>{opt(EXAMPLES)}</select></label></div><p hidden>',
        tiles=[
            (f"{e['limit_quarters']['3'][1]:.2f} points", f"is how far the claimant count of the middle neighbourhood in England has to be from its comparison in the third year, before the gap is larger than nine in ten made-up neighbourhoods had (start in 2023). That is {e['third_year_share_of_claimants'][1]:.0%} of its claimants"),
            (f"{lim['crossed_once_in_three_years']:.0%}", f"of made-up neighbourhoods with no known scheme went over their limit at least once in three years. Only {lim['crossed_last_two_years_same_side']:.0%} did so in both of the last two years on the same side"),
            (f"{main_['against']['region_tenth']['smaller_by']:.1f}% closer", f"than the average of areas in the same region and deprivation tenth ({main_['methods']['tool']['mean']:.3f} points against {main_['methods']['region_tenth']['mean']:.3f}, start in 2023). Two rivals are closer: the rest of the council has {main_['methods']['council']['mean']:.3f}, and a straight-line fit that names no places has {main_['methods']['fit']['mean']:.3f}. The tool's gap is {near['smaller_by']}% smaller than the first (95% range {near['range'][0]}% to {near['range'][1]}%) and {line['smaller_by']}% smaller than the second ({line['range'][0]}% to {line['range'][1]}%)"),
        ],
        data={"neighbourhoods": places, "councils": w.councils, "regions": w.regions, "good": tables.how_good(), "size": size, "of": [list(x) for x in tables.made_up()["of"]], "months": w.months.tolist(), "pack": block},
        map_js=js,
        legend_html='<div class="legend" id="key"></div><p class="lede" id="note" style="margin-top:8px"></p>',
        body='<h2>Your area</h2><div class="bars" id="answer"><p id="where" style="margin:0 0 10px">Opening the tables.</p><div id="result" role="status"></div><button type="button" id="save" hidden>Save the years as a spreadsheet</button></div>'
        f"<h2>How big must a gap be?</h2><p class=\"lede\">The gap that nine in ten made-up neighbourhoods stayed under, for a place with 4 claimants in 100 and 5,000 residents aged 16 to 64. In the third year it is {since['3']['start_2023']:.2f} points for a start in 2023, and {since['3']['highest']:.2f} for the start year with the widest gaps. It mostly grows with the years, jumps where the pandemic of 2020 comes after the start, and dips for a while after it. The place matters a lot too: for a start in 2023 the third-year limit is between {spread[0]:.2f} and {spread[1]:.2f} points in eight of ten neighbourhoods.</p>"
        + limit_chart(m, 900, 300, "wide") + limit_chart(m, 360, 300, "narrow")
        + f"<h2>How good is the comparison?</h2><p class=\"lede\">Mean gap in points for {m['made_up']['test']:,} made-up neighbourhoods in {m['councils']['test']} councils held back, 2023 to 2025. Shorter is better.</p>"
        + bars([(names[k], main_["methods"][k]["mean"], k != "tool") for k in order], top=max(main_["methods"][k]["mean"] for k in order), fmt="{:.3f}")        + f"<h2>Does the limit hold?</h2><p class=\"lede\">The limit was built so that 90% of neighbourhoods stay under it. This is how many did in the test. In places with many claimants it is a little too low, so do not lean on a gap that is only just over. The last column is the middle limit over all three years, 2023 to 2025, of the neighbourhoods in the test. It is lower than the {e['limit_quarters']['3'][1]:.2f} points at the top of the page, which is for the third year alone and for England's neighbourhoods.</p>"
        + table(["Made-up neighbourhoods", "Stayed under", "95% range", "Middle limit, years one to three together"], [row("All", lim["main"]), *(row(k[0].upper() + k[1:], d) for k, d in lim["by_kind"].items()), row("The third with the fewest claimants", lim["by_level"]["low"]), row("The middle third", lim["by_level"]["middle"]), row("The third with the most claimants", lim["by_level"]["high"]), row(f"The {pride['neighbourhoods']} real Pride in Place neighbourhoods, before the money", pride["limit"])]),
        footer=f"{tool.MEASURE}, January 2013 to November 2026. The benefit rules changed with Universal Credit between 2016 and 2018, and the count more than doubled in the pandemic. Crime, health, house prices and pride in a place are not in it. {html.escape(note.CREDIT)} Contains OS data &copy; Crown copyright and database right 2026. Contains Royal Mail data &copy; Royal Mail copyright and database right 2026. Built by Air &amp; Flood Consultants. Code: Apache 2.0.",
        centre=(52.9, -1.6),
        zoom=6,
    )
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/index.html").write_text(page, encoding="utf-8")
    print(f"docs/index.html {len(page) / 1e6:.1f} MB, tables {len(block) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
