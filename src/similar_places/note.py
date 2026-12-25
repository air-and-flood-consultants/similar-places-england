"""The two-page note for a neighbourhood board, and the spreadsheet."""

from __future__ import annotations

import csv
import html
import io

CREDIT = "Source: Office for National Statistics and Department for Work and Pensions (claimant count, through Nomis), ONS mid-year population estimates and the English Indices of Deprivation 2019, licensed under the Open Government Licence v3.0. Neighbourhood names: House of Commons Library, Open Parliament Licence v3.0."
COLUMNS = ["year", "months", "area", "comparison", "gap", "limit", "over_the_limit", "gap_in_claimants", "made_up_with_a_gap_as_large", "made_up"]
CAUTION = "Claimants in 100 residents aged 16 to 64. The gap does not show why the area moved. The limit is the gap that nine in ten made-up neighbourhoods like it stayed under. Counts of January 2013 to November 2026."


def spreadsheet(a: dict) -> str:
    """The years as CSV, with the caution in every row."""
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["area_name", "start_year", *COLUMNS, "caution"])
    for y in a["years"]:
        w.writerow([a["place"]["name"], a["start"], *(("yes" if y[c] else "no") if c == "over_the_limit" else y[c] for c in COLUMNS), CAUTION])
    return f.getvalue()


def chart(a: dict, wide: int = 760, high: int = 300) -> str:
    """Both lines by quarter as an SVG picture."""
    own, other, t = a["quarters"]["area"], a["quarters"]["comparison"], a["quarters"]["start_at"]
    top = max(*own, *other) * 1.08
    step = next(s for s in (0.5, 1, 2, 5, 10) if top / s <= 6)
    x = lambda i: 40 + (wide - 60) * i / (len(own) - 1)  # noqa: E731
    y = lambda v: high - 28 - (high - 50) * v / top  # noqa: E731
    line = lambda v: " ".join(f"{x(i):.1f},{y(p):.1f}" for i, p in enumerate(v))  # noqa: E731
    grid = "".join(f'<line x1="40" x2="{wide - 20}" y1="{y(k * step):.1f}" y2="{y(k * step):.1f}" stroke="#e3e5e8"/><text x="34" y="{y(k * step) + 4:.1f}" text-anchor="end">{k * step:g}</text>' for k in range(int(top / step) + 1))
    years = "".join(f'<text x="{x(4 * k):.1f}" y="{high - 8}" text-anchor="middle">{2013 + k}</text>' for k in range(0, 14, 2))
    return (f'<svg viewBox="0 0 {wide} {high}" role="img" aria-label="Line chart of claimants in 100 residents aged 16 to 64 by quarter, the area and its comparison. The table holds the yearly figures." style="width:100%;font:12px system-ui,sans-serif;fill:#5c5c5c">'
            f'{grid}{years}<line x1="{x(t - 0.5):.1f}" x2="{x(t - 0.5):.1f}" y1="14" y2="{high - 28}" stroke="#5c5c5c" stroke-dasharray="4 4"/><text x="{x(t - 0.5) + 5:.1f}" y="20">start of {a["start"]}</text>'
            f'<polyline points="{line(other)}" fill="none" stroke="#f47230" stroke-width="2" stroke-dasharray="6 3"/><polyline points="{line(own)}" fill="none" stroke="#1b64be" stroke-width="2.5"/></svg>'
            '<p class="key"><b style="color:#1b64be">Solid blue:</b> this area. <b style="color:#b84a10">Dashed orange:</b> the comparison made from places like it.</p>')


def page(a: dict) -> str:
    """A note of about two pages. It opens in a browser or a word processor."""
    e = lambda s: html.escape(str(s))  # noqa: E731
    p = a["place"]
    rows = "".join(f"<tr><td>{y['year']}{'' if y['months'] == 12 else ' (Jan to Nov)'}</td><td>{y['area']:.2f}</td><td>{y['comparison']:.2f}</td><td>{y['gap']:+.2f}</td><td>{y['limit']:.2f}</td><td>{'yes' if y['over_the_limit'] else 'no'}</td><td>{y['gap_in_claimants']:+,}</td><td>{y['made_up_with_a_gap_as_large']} of {y['made_up']}</td></tr>" for y in a["years"])
    like = "".join(f"<tr><td>{e(s['name'])}, {e(s['council'])}</td><td>{s['weight']:.0%}</td><td>{s['before']:.1f}</td><td>{s['last_full_year']:.1f}</td></tr>" for s in a["similar_places"][:10])
    g = a["how_good"]
    return f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>{e(p['name'])}: the claimant count beside places like it</title>
<style>body{{font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;max-width:800px;margin:24px auto;padding:0 16px;color:#191919}}h1{{font-size:22px;line-height:1.25}}h2{{font-size:16px;margin:20px 0 4px}}table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border-bottom:1px solid #e3e5e8;padding:4px 6px;text-align:right}}td:first-child,th:first-child{{text-align:left}}.key,footer{{font-size:12px;color:#5c5c5c}}</style></head><body>
<h1>{e(p['name'])}, {e(' and '.join(p['councils']))}: the claimant count beside places like it</h1>
<p>{p['small_areas']} small census areas, {p['people_16_to_64']:,} residents aged 16 to 64 in {p['people_in_year']}. Start year: {a['start']}.</p>
<p><b>{e(a['finding'])}</b></p>
{chart(a)}
<h2>Year by year</h2><p>{e(a['measure'])}. The limit is the gap that nine in ten made-up neighbourhoods like it stayed under.</p>
<table><tr><th>Year</th><th>This area</th><th>Comparison</th><th>Gap</th><th>Limit</th><th>Over it?</th><th>Gap in people</th><th>Made-up places with a gap as large</th></tr>{rows}</table>
<h2>The places most like it before {a['start']}</h2><p>The comparison is a mix of {a['places_used']} neighbourhoods, put right for what still set them apart from this area. These count for most. They are at least 2 km away and not on the government's lists of Town Deals and Pride in Place. Other schemes there are not known.</p>
<table><tr><th>Neighbourhood</th><th>Weight</th><th>Claimants in 100 in {a['before']['year']}</th><th>in 2025</th></tr>{like}</table>
<h2>Read this with it</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in a['read_this'])}</ul>
<h2>How good is the comparison?</h2><p>Where nothing special is known, the mean gap was {g['mean_gap_where_nothing_special_is_known']:.3f} points. The average of areas in the same region and deprivation tenth was {g['with_the_average_of_the_same_region_and_deprivation_tenth']:.3f} out, and a straight-line fit that names no places {g['with_a_straight_line_fit_that_names_no_places']:.3f}. Tested on {e(g['tested_on'])}.</p>
<footer>{e(CREDIT)} Made with similar-places-england by Air &amp; Flood Consultants.</footer></body></html>
"""
