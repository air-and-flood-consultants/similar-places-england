import csv
import io
import json
from pathlib import Path

import numpy as np
import pytest

from similar_places import cli, model, note, tables, tool

HERE = Path(__file__).parent
KNOWN = json.loads((HERE / "known.json").read_text())
HEBDEN = "Hebden Bridge, Calderdale"


@pytest.fixture(scope="module")
def hebden():
    return tool.compare(HEBDEN, 2023)


# the sums


@pytest.mark.parametrize("case", KNOWN, ids=lambda c: f"{c['start']}-{c['small_areas'][0]}")
def test_the_tool_gives_the_gaps_of_the_test(case):
    area = tool.Area(tool._pick(case["small_areas"]))
    line, _, x = tool.comparison(area, case["start"])
    gap = tool._years(area.rate[-len(line):] - line, case["start"])
    assert np.allclose(gap, case["gaps"], atol=0.002)
    assert x.min() >= 0 and abs(x.sum() - 1) < 1e-9


@pytest.fixture
def world():
    """The tables, to be changed in a test and put back after it."""
    w = tables.world()
    keep = w.claim.copy(), w.m_rate.copy()
    tool._fit.cache_clear()
    yield w
    w.claim, w.m_rate = keep
    tool._fit.cache_clear()


def add_one(w, small, start):
    """One more claimant in 100 residents in these small areas, from the start year on, in every table the tool reads."""
    t = model.quarters_before(start)
    w.claim[small, t:] += w.pop[small, t:] / 100
    for m in np.unique(w.msoa[small]):
        i = w.msoa == m
        w.m_rate[m] = w.claim[i].sum(0) / w.pop[i].sum(0) * 100
    tool._fit.cache_clear()


def gaps(places, start):
    area = tool.Area(tool._pick(places))
    line, *_ = tool.comparison(area, start)
    return area.rate[-len(line):] - line


# councils with one neighbourhood that is not on a list, where the first version hid up to two thirds of a change, and ordinary ones
@pytest.mark.parametrize("start", [2016, 2023])
@pytest.mark.parametrize("council", ["Darlington", "Burnley", "Nuneaton and Bedworth", "Peterborough", "Calderdale", "Camden"])
def test_a_change_in_the_area_itself_comes_out_whole(world, council, start):
    """The area's own later counts must not be in anything the comparison is made from."""
    n = tables.neighbourhoods()
    m = np.flatnonzero((n.council == council).to_numpy() & world.may)[0]
    for small in (np.flatnonzero(world.msoa == m), np.flatnonzero(world.msoa == m)[:2]):  # a whole neighbourhood, and a part of one
        codes = tables.small_areas().query("census == 2021")
        places = codes.index[codes.area.isin(small)].tolist()
        before = gaps(places, start)
        add_one(world, small, start)
        assert np.allclose(gaps(places, start) - before, 1, atol=1e-6)


def test_a_change_next_door_is_not_in_the_comparison(world):
    area = tool.Area(tool._pick("Camden Town & Mornington Crescent, Camden"))
    close = np.flatnonzero((((world.m_xy - area.xy) ** 2).sum(1) <= tool.NEAR**2) & world.may)
    close = close[~np.isin(close, area.msoas)]
    before = tool.comparison(area, 2023)[0]
    add_one(world, np.flatnonzero(np.isin(world.msoa, close)), 2023)
    assert len(close) > 3 and np.allclose(before, tool.comparison(area, 2023)[0], atol=1e-6)


def test_a_change_in_the_whole_council_stays_in_the_gap_where_no_other_place_of_it_can_be_used(world):
    n = tables.neighbourhoods()
    name = n.name[np.flatnonzero((n.council == "Darlington").to_numpy() & world.may)[0]] + ", Darlington"
    before = gaps(name, 2023)
    said = " ".join(tool.compare(name, 2023)["read_this"])
    assert "No other neighbourhood in Darlington could be used" in said and "taken out of the gap" not in said
    add_one(world, np.flatnonzero(np.isin(world.msoa, np.flatnonzero(n.council == "Darlington"))), 2023)
    assert np.allclose(gaps(name, 2023) - before, 1, atol=1e-6)


@pytest.mark.parametrize("name,free", [("Cliviger, Worsthorne & Lane Bottom, Burnley", 1), (2, 2), (3, 3), (4, 4), (HEBDEN, None)])
def test_what_it_says_of_a_change_in_the_whole_council_is_what_happens(world, name, free):
    n = tables.neighbourhoods()
    if isinstance(name, int):  # the first neighbourhood of England with so many others to use
        name = next(f"{n.name[m]}, {n.council[m]}" for m in range(len(n)) if world.may[m] == 0 and tool.others(tool.Area(np.flatnonzero(world.msoa == m))) == free)
    area = tool.Area(tool._pick(name))
    before, said = gaps(name, 2023), " ".join(tool.compare(name, 2023)["read_this"])
    add_one(world, np.flatnonzero(np.isin(world.msoa, np.flatnonzero(world.m_council == area.council))), 2023)
    stays = gaps(name, 2023) - before
    if free:
        low, high = tool.STAYS[free]
        assert tool.others(area) == free and (stays > low / 100 - 0.005).all() and (stays < high / 100 + 0.005).all()
        assert f"Only {free} other neighbourhood" in said and f"between {low}% and {high}%" in said and "almost all" not in said and "0% of the places" not in said
    else:
        assert stays.max() < 0.12 and "almost all of a change that touched a whole council was usually taken out" in said


def test_the_fit_without_some_places_is_the_fit_learned_on_the_others():
    r = np.random.default_rng(1)
    x, y, may = r.normal(size=(60, 4)), r.normal(size=(60, 2)), np.arange(60) != 7
    out = np.array([3, 7, 20])  # 7 may not be used anyway
    mx, my, b = model.Fit(x, y, may, 0.01).without(out)
    left = np.setdiff1d(np.arange(60), out)
    mx2, my2, b2 = model.Fit(x[left], y[left], np.ones(57, bool), 0.01).without(np.array([], int))
    assert np.allclose(mx, mx2) and np.allclose(my, my2) and np.allclose(b, b2)


def test_a_comparison_below_nought_is_no_answer(monkeypatch):
    real = tool.comparison
    monkeypatch.setattr(tool, "comparison", lambda area, start: (real(area, start)[0] - 5, *real(area, start)[1:]))
    with pytest.raises(tool.CannotAnswer, match="below nought"):
        tool.compare(HEBDEN, 2023)


def test_the_limit_is_the_gap_that_nine_in_ten_like_places_stayed_under():
    n = model.LIKE
    level, size = np.full(n + 50, 4.0), np.full(n + 50, 5000.0)
    level[n:], size[n:] = 12.0, 12_000.0  # unlike, with huge gaps that must not count
    gaps = np.concatenate([np.linspace(-1, 1, n), np.full(50, 99.0)])[:, None]
    assert model.limits([4.0], [5000.0], level, size, gaps)[0, 0] == pytest.approx(0.9, abs=0.01)


def test_the_places_compared_with(hebden):
    n, w = tables.neighbourhoods(), tables.world()
    area = tool.Area(tool._pick(HEBDEN))
    _, i, _ = tool.comparison(area, 2023)
    assert len(set(i.tolist())) == tool.PLACES and w.may[i].all()
    assert (np.sqrt(((w.m_xy[i] - area.xy) ** 2).sum(1)) > tool.NEAR).all()
    assert n.code[tables.areas().neighbourhood[area.i].iloc[0]] not in {s["code"] for s in hebden["similar_places"]}
    weight = [s["weight"] for s in hebden["similar_places"]]
    assert weight == sorted(weight, reverse=True) and sum(weight) <= 1.001


def test_a_gap_is_over_the_limit_only_when_the_figures_shown_say_so(hebden):
    for a in (hebden, tool.compare(HEBDEN, 2016)):
        for y in a["years"]:
            assert y["over_the_limit"] == (abs(y["gap"]) > y["limit"])
            assert abs(y["area"] - y["comparison"] - y["gap"]) < 0.0151


# the tables


def test_the_tables():
    a, n, w, s = tables.areas(), tables.neighbourhoods(), tables.world(), tables.small_areas()
    assert len(a) == len(w.claim) == 32744 and len(n) == 6856
    assert a.e.between(80_000, 656_000).all() and a.n.between(5_000, 658_000).all()
    assert not a.isna().any().any() and s.index.str.startswith("E01").all() and s.index.is_unique
    assert set(s[s.census == 2021].area) == set(range(len(a)))
    assert w.claim.min() >= 0 and w.pop.min() > 0 and w.months.tolist()[-1] == 2 and w.months.sum() == 167
    assert w.claim.shape[1] == 56 and len(w.regions) == 9 and len(w.councils) == 296
    assert set(n.region) == set(w.regions) and (w.may == (np.bincount(a.neighbourhood, a.listed) == 0)).all()


def test_no_gap_comes_from_the_border_change():
    """The count is by the areas of 2011 until 2025 and of 2021 after. England must not jump there."""
    w = tables.world()
    y = (w.claim[:, 48:52].mean(1).sum() / w.pop[:, 48].sum(), w.claim[:, 52].sum() / w.pop[:, 52].sum())
    assert abs(y[1] / y[0] - 1) < 0.05


def test_made_up_neighbourhoods_are_of_the_size_that_is_promised():
    m = tables.made_up()
    assert m["gap"].shape == (3000, 78) and np.isfinite(m["gap"]).all()
    assert m["size"].min() < 1300 and m["size"].max() > 11_000


# asking for a place


def test_one_area_by_name_code_small_areas_and_postcode():
    by_name = tool._pick(HEBDEN)
    row = next(r for r in tool.find("Calderdale") if r["name"] == "Hebden Bridge")
    assert tool._pick(row["code"]) == tool._pick(row["small_areas"]) == tool._pick("  hebden   bridge , CALDERDALE ") == by_name
    assert tool._pick([HEBDEN, row["small_areas"][0]]) == by_name  # named twice, counted once
    one = tool._pick("HX7 6EU")
    assert len(one) == 1 and one == tool._pick("hx76eu") and one[0] in by_name


def test_every_neighbourhood_is_found_by_its_own_name_and_council():
    """Hundreds of names have a comma in them, and so do some councils."""
    n, own = tables.neighbourhoods(), tables.world().msoa
    commas = n.name.str.contains(",") | n.council.str.contains(",")
    assert commas.sum() > 699 and n.council.str.contains(",").any()
    for i in range(len(n)):
        assert tool._areas_of(f"{n.name[i]}, {n.council[i]}") == np.flatnonzero(own == i).tolist(), n.name[i]
    once = n.name[commas & ~n.name.str.lower().duplicated(keep=False)]
    for i, name in once.items():
        assert tool._areas_of(name) == np.flatnonzero(own == i).tolist(), name


@pytest.mark.parametrize("place,words", [
    ("Holborn, St Giles, Camden", "Did you mean: Holborn, St Giles & Bloomsbury South, Camden"),
    ("Wittering, Peterborough", "Did you mean: Barnack, Wittering & Wansford, Peterborough"),
    ("PE13", "part of a postcode"),
    ("PE1 3", "part of a postcode"),
    ("CF10 1EP", "not a postcode in use in England"),
    ("EH1 1YZ", "not a postcode in use in England"),
    ("ZZ1 1AA", "not a postcode in use in England"),
    ("W01000001", "not in England"),
    ("S01006506", "not in England"),
    ("E01999999", "no small area"),
    ("E02999999", "no neighbourhood"),
    ("E05000001", "ward"),
    ("Calderdale", "whole council"),
    ("Hebden Brige", "No neighbourhood"),
    ("Hebden", "Did you mean: Hebden Bridge, Calderdale"),
    ("Town Centre", "No neighbourhood"),
    ("", "No neighbourhood"),
])
def test_places_it_says_no_to(place, words):
    with pytest.raises(tool.CannotAnswer, match=words):
        tool.compare(place, 2023)


def test_a_name_that_several_places_have():
    n = tables.neighbourhoods()
    name = n.name.value_counts().index[0]
    with pytest.raises(tool.CannotAnswer, match="Please add the council"):
        tool.compare(name, 2023)


@pytest.mark.parametrize("start,words", [(2014, "from 2015 to 2026"), (2027, "from 2015 to 2026"), ("soon", "not a year"), (None, "not a year")])
def test_years_it_says_no_to(start, words):
    with pytest.raises(tool.CannotAnswer, match=words):
        tool.compare(HEBDEN, start)


def test_nothing_named_too_small_and_too_large():
    with pytest.raises(tool.CannotAnswer, match="at least one"):
        tool.compare([], 2023)
    w = tables.world()
    first = tables.small_areas().query("census == 2021").reset_index().drop_duplicates("area").set_index("area").code
    with pytest.raises(tool.CannotAnswer, match="no neighbourhoods under 1,000"):
        tool.compare(first[int(np.argmin(w.pop[:, 36]))], 2023)
    with pytest.raises(tool.CannotAnswer, match="Please choose a smaller area"):
        tool.compare([r["code"] for r in tool.find("Calderdale")], 2023)


@pytest.mark.parametrize("council", ["Isles of Scilly", "City of London"])
def test_the_smallest_councils_answer_or_say_why_not(council):
    for r in tool.find(council):
        for ask in (lambda c: tool.compare(c, 2023), tool.plan):
            try:
                assert ask(r["code"])["finding"]
            except tool.CannotAnswer as e:
                assert len(str(e)) > 40


def test_every_neighbourhood_gets_a_plan_or_a_reason():
    v = tool.everywhere()
    n = tables.neighbourhoods()
    none = np.flatnonzero(np.isnan(v["limits"][:, 2]))
    assert len(none) == 40
    assert v["size"].min() >= tool.FEWEST  # the map says that grey is too large or too many claimants, not too small
    for i in none[:8]:
        with pytest.raises(tool.CannotAnswer):
            tool.plan(n.code[i])
    for i in np.flatnonzero(~np.isnan(v["limits"][:, 2]))[::800]:
        assert tool.plan(n.code[i])["years"][2]["limit"] == pytest.approx(v["limits"][i, 2], abs=0.0051)


# a drawn border


def square(folder, lon, lat, half=0.02, name="area.geojson"):
    ring = [[lon - half, lat - half], [lon + half, lat - half], [lon + half, lat + half], [lon - half, lat + half], [lon - half, lat - half]]
    f = folder / name
    f.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [ring]}}]}))
    return f


def test_a_border_takes_the_small_areas_with_their_middle_inside(tmp_path):
    got = tool.inside(square(tmp_path, -1.86, 53.72))  # Halifax
    a = tables.areas().iloc[got]
    assert len(got) > 3 and set(a.council) == {"Calderdale"}
    assert np.hypot(a.e - a.e.mean(), a.n - a.n.mean()).max() < 4000


def test_a_hole_in_a_border_is_left_out(tmp_path):
    f = square(tmp_path, -1.86, 53.72)
    g, small = json.loads(f.read_text()), json.loads(square(tmp_path, -1.86, 53.72, 0.01, "hole.geojson").read_text())
    whole, hole = tool.inside(f), tool.inside(tmp_path / "hole.geojson")
    g["features"][0]["geometry"]["coordinates"].append(small["features"][0]["geometry"]["coordinates"][0])
    f.write_text(json.dumps(g))
    assert set(tool.inside(f)) == set(whole) - set(hole) and hole


@pytest.mark.parametrize("lon,lat", [(-3.18, 51.48), (-3.19, 55.95), (2.35, 48.86), (0.0, 0.0)], ids=["Cardiff", "Edinburgh", "Paris", "sea"])
def test_a_border_outside_england(tmp_path, lon, lat):
    with pytest.raises(tool.CannotAnswer, match="not in England"):
        tool.compare(None, 2023, square(tmp_path, lon, lat))


def test_files_that_are_not_a_border(tmp_path):
    f = tmp_path / "x.geojson"
    with pytest.raises(tool.CannotAnswer, match="Could not read"):
        tool.inside(f)
    ring = '{"type": "Polygon", "coordinates": %s}'
    broken = ['{"type": "FeatureCollection", "features": [null]}', '{"type": "FeatureCollection", "features": null}', "3", ring % '[[["a", "b"], ["c", "d"]]]', ring % "null", ring % "[[1, 2, 3]]", ring % "[[[1], [2]]]", ring % '"abc"', '{"type": "MultiPolygon", "coordinates": [1]}']
    for text, words in (*((t, "not a GeoJSON file") for t in broken), (ring % "[[]]", "no border"), (ring % "[[[NaN, 51], [0, 52], [1, 51]]]", "not latitude and longitude"), ("not json", "not a GeoJSON"), ("[1, 2]", "not a GeoJSON"), ('{"type": "Point", "coordinates": [0, 51]}', "no border"), ('{"type": "FeatureCollection", "features": []}', "no border"), ('{"type": "Polygon", "coordinates": [[[400000, 420000], [401000, 420000], [401000, 421000], [400000, 420000]]]}', "not latitude and longitude")):
        f.write_text(text)
        with pytest.raises(tool.CannotAnswer, match=words):
            tool.inside(f)


# what it says


def test_it_warns_where_it_should(hebden):
    said = lambda a: " ".join(a["read_this"])  # noqa: E731
    assert said(hebden).startswith(tool.NOT_PROOF) and tool.PANDEMIC_BEFORE in said(hebden) and tool.CREDIT_YEARS not in said(hebden)
    early = said(tool.compare(HEBDEN, 2016))
    assert tool.CREDIT_YEARS in early and tool.PANDEMIC_AFTER in early
    a, n = tables.areas(), tables.neighbourhoods()
    listed = n.code[int(a.neighbourhood[a.pride_place == 1].iloc[0])]
    assert "Pride in Place phase 2" in said(tool.compare(listed, 2023)) and "only just over" in said(tool.compare(listed, 2023))
    two = tool.compare([r["code"] for c in ("Calderdale", "Cornwall") for r in tool.find(c)[:1]], 2023)
    assert "in 2 councils" in said(two) and "over 5 km" in said(two)


def test_the_last_year_is_marked_as_part_of_a_year(hebden):
    assert [y["months"] for y in hebden["years"]] == [12, 12, 12, 11]
    assert "In 2025" in hebden["finding"]  # the last full year leads
    assert "January to November" in tool.compare(HEBDEN, 2026)["finding"]


def test_the_plan():
    p = tool.plan(HEBDEN)
    assert [y["year_of_the_scheme"] for y in p["years"]] == [1, 2, 3]
    for y in p["years"]:
        assert 0 < y["lowest"] <= y["limit"] <= y["highest"]
    assert tool.NOT_PROOF in p["read_this"]


# the command line, the note, the spreadsheet and the assistant


def test_the_command_line(capsys, tmp_path):
    assert cli.main(["compare", HEBDEN, "--start", "2023"]) == 0
    out = capsys.readouterr().out
    assert "2026 (Jan-Nov)" in out and tool.NOT_PROOF in out and "made-up places with a gap as large" in out
    assert cli.main(["plan", HEBDEN]) == 0 and "Lowest and highest" in capsys.readouterr().out
    assert cli.main(["find", "Calderdale"]) == 0 and "Hebden Bridge, Calderdale  E02" in capsys.readouterr().out
    assert cli.main(["compare", HEBDEN, "--start", "2023", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["start"] == 2023
    assert cli.main(["compare", "PE13", "--start", "2023"]) == 2
    assert "part of a postcode" in capsys.readouterr().err


def test_the_note_and_the_spreadsheet(tmp_path, capsys):
    a, b = tmp_path / "note.html", tmp_path / "years.csv"
    assert cli.main(["compare", HEBDEN, "--start", "2023", "--note", str(a), "--csv", str(b)]) == 0
    text = a.read_text(encoding="utf-8")
    assert "<svg" in text and "Open Government Licence" in text and "does not show why" in text and "nan" not in text.lower().replace("finan", "")
    rows = list(csv.DictReader(io.StringIO(b.read_text(encoding="utf-8-sig"))))
    assert [r["year"] for r in rows] == ["2023", "2024", "2025", "2026"] and all(r["caution"] == note.CAUTION for r in rows)
    assert {r["over_the_limit"] for r in rows} <= {"yes", "no"}


def test_a_folder_that_cannot_be_written_is_named(tmp_path, capsys):
    assert cli.main(["compare", HEBDEN, "--start", "2023", "--csv", str(tmp_path / "none" / "x.csv")]) == 1
    assert "Could not write" in capsys.readouterr().err


def test_the_note_escapes_what_it_prints(hebden):
    odd = hebden | {"place": hebden["place"] | {"name": "<b>x</b>"}}
    assert "<b>x</b>" not in note.page(odd)


def test_the_assistant_gets_the_answer_and_the_reason():
    pytest.importorskip("mcp.server.mcpserver")
    from mcp.server.mcpserver.exceptions import ToolError

    from similar_places import mcp_server

    assert mcp_server.compare_with_similar_places([HEBDEN], 2023)["start"] == 2023
    assert mcp_server.how_big_must_a_change_be([HEBDEN])["years"] and mcp_server.find_neighbourhoods("Calderdale")
    with pytest.raises(ToolError, match="part of a postcode"):
        mcp_server.compare_with_similar_places(["PE13"], 2023)
