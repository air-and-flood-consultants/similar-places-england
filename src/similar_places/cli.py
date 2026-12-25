"""Command line: similar-places compare | plan | find"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, note
from .tool import CannotAnswer, compare, find, plan


def _head(p):
    print(f"{p['name']} ({' and '.join(p['councils'])}): {p['small_areas']} small census areas, {p['people_16_to_64']:,} residents aged 16 to 64" + (f" in {p['people_in_year']}" if "people_in_year" in p else ""))


def _read(lines):
    print("\nRead this:")
    for x in lines:
        print(f"  - {x}")


def _compare(a):
    _head(a["place"])
    print(f"\n{a['finding']}\n\n{a['measure']}. Start year {a['start']}.\n")
    print(f"  {'Year':<16}{'this area':>10}{'comparison':>12}{'gap':>8}{'limit':>8}{'over it?':>10}{'people':>8}   made-up places with a gap as large")
    print(f"  {a['before']['year']:<16}{a['before']['area']:>10.2f}{'the year before the start':>30}")
    for y in a["years"]:
        print(f"  {str(y['year']) + ('' if y['months'] == 12 else ' (Jan-Nov)'):<16}{y['area']:>10.2f}{y['comparison']:>12.2f}{y['gap']:>+8.2f}{y['limit']:>8.2f}{'yes' if y['over_the_limit'] else 'no':>10}{y['gap_in_claimants']:>+8,}   {y['made_up_with_a_gap_as_large']} of {y['made_up']}")
    print(f"\n  {'Places most like it before ' + str(a['start']):<62}{'weight':>8}{a['before']['year']:>7}{'2025':>7}")
    for s in a["similar_places"][:10]:
        print(f"  {(s['name'] + ', ' + s['council'])[:60]:<62}{s['weight']:>8.0%}{s['before']:>7.1f}{s['last_full_year']:>7.1f}")
    _read(a["read_this"])
    g = a["how_good"]
    print(f"\nHow good is this? Where nothing special is known, the mean gap was {g['mean_gap_where_nothing_special_is_known']:.3f} points. The average of the same region and deprivation tenth was {g['with_the_average_of_the_same_region_and_deprivation_tenth']:.3f} out, and a straight-line fit that names no places {g['with_a_straight_line_fit_that_names_no_places']:.3f}.\nTested on {g['tested_on']}.")


def _plan(a):
    _head(a["place"])
    print(f"\n{a['finding']}\n\n{a['measure']}. Now {a['now']:.2f}, about {a['claimants_now']:,} people.\n")
    print(f"  {'Year of the scheme':<20}{'limit':>7}{'people':>8}{'of claimants now':>18}{'lowest':>9}{'highest':>9}")
    for y in a["years"]:
        print(f"  {y['year_of_the_scheme']:<20}{y['limit']:>7.2f}{y['claimants']:>8,}{y['share_of_claimants_now']:>18.0%}{y['lowest']:>9.2f}{y['highest']:>9.2f}")
    print("  Limit: for a start in 2023. Lowest and highest: over the start years 2015 to 2025.")
    _read(a["read_this"])


def _find(d):
    for r in d:
        print(f"{r['name']}, {r['council']}  {r['code']}  {r['people_16_to_64']:,} residents aged 16 to 64, {r['claimants_in_100_in_2026']:.1f} claimants in 100 in 2026")
        print("    " + " ".join(r["small_areas"]))


def _write(path, text) -> bool:
    try:
        Path(path).write_text(text, encoding="utf-8")
    except OSError as e:
        print(f"Could not write {path}: {e.strerror or e}", file=sys.stderr)
        return False
    print(f"Written to {path}")
    return True


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(prog="similar-places", description="Has a neighbourhood in England moved away from places that were like it, and how big must a gap be before it says anything?")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare", help="the area beside a line made from places like it, year by year")
    p = sub.add_parser("plan", help="before a scheme starts: how big would a change have to be to show?")
    for q in (c, p):
        q.add_argument("places", nargs="*", help='small areas (E01...), neighbourhoods (E02... or a name such as "Birchwood West, Lincoln") or full postcodes')
        q.add_argument("--boundary", metavar="FILE", help="a drawn border as GeoJSON. Every small area with its middle inside is used")
    c.add_argument("--start", required=True, help="the first year of the scheme, 2015 to 2026")
    c.add_argument("--note", metavar="FILE", help="write a note of about two pages (HTML), for a browser or a word processor")
    c.add_argument("--csv", metavar="FILE", help="write the years as a spreadsheet file")
    f = sub.add_parser("find", help="the neighbourhoods of a council and their small areas")
    f.add_argument("council", help='a council ("Lincoln") or part of a neighbourhood\'s name')
    for q in (c, p, f):
        q.add_argument("--json", action="store_true", help="print the full answer as JSON")
    o = ap.parse_args(argv)
    try:
        if o.cmd == "find":
            got, show = find(o.council), _find
        elif o.cmd == "plan":
            got, show = plan(o.places, o.boundary), _plan
        else:
            got, show = compare(o.places, o.start, o.boundary), _compare
            files = [(o.note, lambda: note.page(got)), (o.csv, lambda: "\ufeff" + note.spreadsheet(got))]
            if any(path for path, _ in files):
                return 0 if all([_write(path, text()) for path, text in files if path]) else 1
    except CannotAnswer as e:
        print(e, file=sys.stderr)
        return 2
    print(json.dumps(got, indent=2, ensure_ascii=False)) if o.json else show(got)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
