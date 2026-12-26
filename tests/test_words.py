"""Every number in the README, the METHOD and the page equals the results files or the tool's own answer."""

import json
import re
from pathlib import Path

import pytest

from similar_places import tables, tool

ROOT = Path(__file__).resolve().parents[1]
M, CHOSEN, DRAWS, FAR, FIRST = (json.loads((ROOT / f"results/{f}.json").read_text()) for f in ("metrics", "choosing", "robust_draws", "robust_distance", "first_version"))
README, METHOD, PAGE = ((ROOT / f).read_text(encoding="utf-8") for f in ("README.md", "docs/METHOD.md", "docs/index.html"))
SPREAD, WHOLE = M["spread_of_the_third_year_limit"], json.loads((ROOT / "results/robust_council.json").read_text())["left_in_the_gap"]
WAY, AGAINST, LIMIT, E, PRIDE, SINCE = M["main"]["methods"], M["main"]["against"], M["limit"], M["england"], M["pride_places"], M["years_since"]


def flat(text):
    return " ".join(text.replace("**", "").split())


def three(x):
    return f"{x:.3f}"


def pct(x):
    return f"{x:.1%}"


def to(v):
    return f"{v[0]}% to {v[1]}%"


def rows(text, start):
    """The cells of the table rows that begin with these words."""
    return [[c.strip() for c in v.replace("*", "").strip("|").split("|")][1:] for v in text.splitlines() if v.replace("*", "").startswith(f"| {start} |")]


NAMES = {"england": "England's change", "path_only": "Places with the same past path, nothing else", "region_tenth": "Average of the same region and deprivation tenth", "no_path": "Same council and as deprived, nothing about the past path", "mix": "The places most like it, not put right by the fit", "council": "Rest of the council", "fit": "Straight-line fit that names no places", "tool": "This tool"}


@pytest.mark.parametrize("k", NAMES)
def test_the_table_of_methods(k):
    assert rows(README, NAMES[k]) == [[three(WAY[k]["mean"]), three(WAY[k]["nine_in_ten"])]]


def test_the_table_of_start_years():
    for s, words in {"2016": "as Universal Credit spreads", "2018": "runs into the pandemic", "2020": "the pandemic", "2022": "after it", "2023": "the main test"}.items():
        d = M["by_start"][s]["methods"]
        assert rows(README, f"{s}, {words}") == [[three(d[k]["mean"]) for k in ("tool", "region_tenth", "council", "fit")]]


def test_the_table_of_limits():
    kinds = {"London": LIMIT["by_kind"]["London"], "Other towns and cities": LIMIT["by_kind"]["other towns and cities"], "Rural places": LIMIT["by_kind"]["rural places"], "The third with the fewest claimants": LIMIT["by_level"]["low"], "The middle third": LIMIT["by_level"]["middle"], "The third with the most claimants": LIMIT["by_level"]["high"], "186 real Pride in Place neighbourhoods, before the money": PRIDE["limit"]}
    for name, d in kinds.items():
        assert rows(METHOD, name) == [[pct(d["under"]), f"{pct(d['range'][0])} to {pct(d['range'][1])}"]], name


@pytest.mark.parametrize("words", [
    f"In 2026 England has {E['level_2026']}.",
    f"the gap has to be over {E['limit_quarters']['3'][1]:.2f} points in the third year, for a start in 2023. That is about {E['third_year_people'][1]:.0f} people, or {E['third_year_share_of_claimants'][1]:.0%} of its claimants.",
    f"the limit in the third year is between {SPREAD['places_2023_tenths'][0]:.2f} and {SPREAD['places_2023_tenths'][1]:.2f} points in eight of ten neighbourhoods. For a place with 4 claimants in 100 and 5,000 residents aged 16 to 64 it is {SINCE['3']['start_2023']:.2f}. For the same place it runs from {SINCE['3']['lowest']:.2f} to {SINCE['3']['highest']:.2f} over the start years 2015 to 2023. The widest is a start in 2019",
    f"Without the starts of 2018 to 2020, which run into it, the range is {SPREAD['starts_without_2018_to_2020'][0]:.2f} to {SPREAD['starts_without_2018_to_2020'][1]:.2f}.",
    f"In 20 other draws it was between {-DRAWS['smaller_than_council'][0]}% larger and {DRAWS['smaller_than_council'][1]}% smaller.",
    f"in 2015 the council was a little better ({three(M['by_start']['2015']['methods']['council']['mean'])} against {three(M['by_start']['2015']['methods']['tool']['mean'])})",
    f"The tool's mean gap is {AGAINST['fit']['smaller_by']}% smaller (95% range {to(AGAINST['fit']['range'])}). For a start in 2026 the two were level ({three(M['by_start']['2026']['methods']['tool']['mean'])} against {three(M['by_start']['2026']['methods']['fit']['mean'])}).",
    f"made the test look better ({three(FIRST['main']['tool'])})",
    f"only {WHOLE['middle']:.2f} points of it was left in the gap in the middle case",
    f"{M['below_nought']['all_starts']} of {M['below_nought']['of']:,} comparisons in the test",
    f"{LIMIT['crossed_once_in_three_years']:.0%} of made-up neighbourhoods went over it at least once in three years. Only {LIMIT['crossed_last_two_years_same_side']:.0%} did so in both of the last two years on the same side.",
    f"We drew {M['made_up']['test']:,} made-up neighbourhoods in {M['councils']['test']} councils held back",
    f"The mean gap is {AGAINST['region_tenth']['smaller_by']}% smaller than with the same region and deprivation tenth (95% range {to(AGAINST['region_tenth']['range'])}).",
    f"with 20 other draws of councils and neighbourhoods it was {to(DRAWS['smaller_than_region_tenth'])} smaller",
    f"The tool's mean gap is only {AGAINST['council']['smaller_by']}% smaller (95% range {to(AGAINST['council']['range'])}).",
    f"In the test {pct(LIMIT['main']['under'])} did (95% range {pct(LIMIT['main']['range'][0])} to {pct(LIMIT['main']['range'][1])}). In the third with the most claimants it was {pct(LIMIT['by_level']['high']['under'])}.",
    f"We took the {PRIDE['neighbourhoods']} of phase 2 as if a scheme had begun in 2023, before any of that money came. {pct(PRIDE['limit']['under'])} stayed under the limit.",
    f"({FAR['2000']['weight_in_same_council']:.0%} by weight on average, at least 2 km away)",
    f"are never used for comparison: {M['listed_neighbourhoods']:,} of {M['neighbourhoods']:,}.",
    f"The tool puts the pieces back together: {M['areas']:,} areas instead of {(tables.small_areas().census == 2021).sum():,}.",
    f"The tool answers for {tool.FEWEST:,} to {tool.MOST:,} residents aged 16 to 64",
])
def test_the_sentences_of_the_readme(words):
    assert words in flat(README)


def test_what_the_readme_says_about_start_years():
    by = {s: d["methods"] for s, d in M["by_start"].items()}
    assert all(d["tool"]["mean"] < d["region_tenth"]["mean"] for d in by.values())  # "smaller for every start year from 2015 to 2026"
    assert all(abs(d["against"]["council"]["smaller_by"]) < 5 for s, d in M["by_start"].items() if s < "2018")  # "the two are close"
    third = {s: v[str(int(s) + 2)] for s, v in M["example_limits"]["4"].items() if int(s) <= 2023}
    assert max(third, key=third.get) == "2019" and [min(third.values()), max(third.values())] == [SINCE["3"]["lowest"], SINCE["3"]["highest"]]


def test_the_choosing_rounds():
    r = CHOSEN["mean_gap_by_round"]
    best = lambda k, start: next(v for m, v in r[k].items() if m.startswith(start))  # noqa: E731  they are sorted, the best first
    t = flat(METHOD)
    assert f"England {three(best('1', 'England'))}, rest of council {three(best('1', 'rest of council'))}, same region and deprivation tenth {three(best('1', 'region and tenth'))}, same level in the year before {three(best('1', 'same level'))}, nearest past paths {three(best('1', 'same path'))}, weighted mix of nearest past paths {three(best('1', 'weighted mix'))}, straight-line fit {three(best('1', 'straight-line fit'))} | {three(best('1', ''))} |" in t
    assert f"about as deprived | {three(best('2', ''))} |" in t
    assert f"a wider choice of the same: {three(best('3', 'alike'))}. A rival that knows council and deprivation but nothing about the path: {three(best('3', 'same council'))}. The fit with council and deprivation: {three(best('3', 'straight-line fit'))} | {three(best('3', ''))} |" in t
    assert f"the mix put right by the fit | {three(best('4', ''))} |" in t
    s = M["settings"]
    ours = r["4"][f"fit with council {tool.COUNCIL_FIT} and alike, {s['places']}, mix, council {s['council']}, share 1.0"]
    assert ours == min(v for d in r.values() for v in d.values())  # the settings of the tool are the ones that won
    others = {m: v for k in "123" for m, v in r[k].items()} | {m: v for m, v in r["4"].items() if m.startswith("straight")}
    assert min(others.values()) > ours * 1.02 and min(others, key=others.get).startswith("straight-line fit")  # "No simpler one came that near"
    assert f"the fit alone was {min(others.values()) / ours - 1:.1%} behind" in t
    lost = FIRST["share_of_a_change_lost"]
    assert f"In the middle neighbourhood {lost['middle']:.0%} of a change was lost, in {lost['over_a_tenth']} of {lost['of']:,} more than a tenth, and in the worst case {lost['worst']:.0%}." in t
    assert f"did worse than a plain average of areas in the same region and deprivation tenth ({three(best('1', 'weighted mix'))} against {three(best('1', 'region and tenth'))})" in flat(README)
    assert f"We chose on {CHOSEN['made_up']:,} made-up neighbourhoods in the first half, with start years {CHOSEN['starts'][0]} to {CHOSEN['starts'][-1]}" in t


KIND, C15 = M["main"]["by_kind"], M["by_start"]["2015"]["against"]["council"]


@pytest.mark.parametrize("words", [
    f"That gives {M['areas']:,} areas.",
    f"{E['december_2025']} in 100 in December 2025 and {E['january_2026']} in January 2026",
    f"the {M['neighbourhoods']:,} middle-sized census areas",
    f"{M['areas_in_two_neighbourhoods']} of our small areas have pieces in two neighbourhoods",
    f"That leaves {M['may_compare']:,} of {M['neighbourhoods']:,}.",
    f"over the other places, up to {M['may_compare']:,},",
    f"We drew {M['made_up']['choose']:,} made-up neighbourhoods in {M['councils']['choose']} councils",
    f"{M['councils']['choose']} to choose on and {M['councils']['test']} for the test",
    f"Mean gap of the tool {three(WAY['tool']['mean'])}, middle {three(WAY['tool']['middle'])}, nine in ten under {three(WAY['tool']['nine_in_ten'])}. Region and tenth: {three(WAY['region_tenth']['mean'])}, {three(WAY['region_tenth']['middle'])} and {three(WAY['region_tenth']['nine_in_ten'])}.",
    f"The tool's mean gap is {AGAINST['region_tenth']['smaller_by']}% smaller than that of region and tenth (95% range {to(AGAINST['region_tenth']['range'])}, by drawing the councils again 2,000 times), {AGAINST['council']['smaller_by']}% smaller than that of the rest of the council ({to(AGAINST['council']['range'])}), {AGAINST['no_path']['smaller_by']}% smaller than with the same council and deprivation and nothing about the path ({to(AGAINST['no_path']['range'])}).",
    f"Against the straight-line fit alone it is {AGAINST['fit']['smaller_by']}% smaller ({to(AGAINST['fit']['range'])}).",
    f"it was worse beyond the scatter for a start in 2015 ({-C15['smaller_by']}%, range {-C15['range'][1]}% to {-C15['range'][0]}%)",
    f"The first version had {three(FIRST['main']['tool'])} for the tool and {three(FIRST['main']['fit'])} for the fit alone. With the repair they have {three(WAY['tool']['mean'])} and {three(WAY['fit']['mean'])}. With the repair and the first setting for the council, the tool has {three(FAR['2000']['tool_with_the_first_council_setting'])}.",
    f"In rural places a plain mix of places with the same past path had {three(KIND['rural places']['path_only']['mean'])}",
    f"With 5 km the tool is no better than the rest of the council with no distance rule ({three(FAR['5000']['council'])}).",
    f"In the middle case {WHOLE['middle']:.2f} points were left in the gap, and in eight of ten between {WHOLE['tenths'][0]:.2f} and {WHOLE['tenths'][1]:.2f}.",
    f"In {M['below_nought']['all_starts']} of {M['below_nought']['of']:,} comparisons (all start years) the line was below nought",
    f"{M['made_up_that_share_ground']['middle']:.0f} of the {M['made_up']['choose']:,} share ground with the middle neighbourhood of those councils, and {M['made_up_that_share_ground']['most']} at most.",
    f"London: {three(KIND['London']['tool']['mean'])} against {three(KIND['London']['region_tenth']['mean'])} for region and tenth. Other towns and cities: {three(KIND['other towns and cities']['tool']['mean'])} against {three(KIND['other towns and cities']['region_tenth']['mean'])}. Rural places: {three(KIND['rural places']['tool']['mean'])} against {three(KIND['rural places']['region_tenth']['mean'])}.",
    f"the gain over region and tenth was {to(DRAWS['smaller_than_region_tenth'])}, over the rest of the council {to(DRAWS['smaller_than_council'])}, and over the fit {to(DRAWS['smaller_than_fit'])}",
    f"With no distance to neighbours the mean gap is {three(FAR['0']['tool'])}, with 5 km instead of 2 km {three(FAR['5000']['tool'])}.",
    f"If listed places are let in, it is {three(M['with_listed_places']['mean'])}.",
    f"On average {FAR['2000']['weight_in_same_council']:.0%} of the weight is in the same council and {FAR['2000']['weight_in_same_region']:.0%} in the same region, and {FAR['2000']['places_with_1_percent']:.0f} places have a weight of 1% or more.",
    f"it held {pct(LIMIT['main']['under'])} (95% range {pct(LIMIT['main']['range'][0])} to {pct(LIMIT['main']['range'][1])}). Over all start years and years it held {pct(LIMIT['all_starts']['under'])}.",
    f"their middle rate before 2023 was {PRIDE['level']} in 100. The tool's mean gap there was {three(PRIDE['methods']['tool']['mean'])}, against {three(PRIDE['methods']['region_tenth']['mean'])} for region and tenth and {three(PRIDE['methods']['fit']['mean'])} for the fit.",
    f"{LIMIT['crossed_once_in_three_years']:.0%} of the made-up neighbourhoods in the test went over the limit in at least one of the three years. {LIMIT['crossed_last_two_years_same_side']:.0%} did so in both 2024 and 2025 on the same side.",
])
def test_the_sentences_of_the_method(words):
    assert words in flat(METHOD)


def test_what_the_method_says_about_the_fit():
    d = {s: x["against"]["fit"] for s, x in M["by_start"].items()}
    gain = [x["smaller_by"] for x in d.values()]
    assert f"between {-min(gain)}% worse and {max(gain)}% better" in flat(METHOD)
    assert [s for s, x in d.items() if x["range"][0] <= 0] == ["2026"]  # "better beyond the scatter for every start but 2026"
    c = {s: x["against"]["council"]["range"] for s, x in M["by_start"].items()}
    assert c["2015"][1] < 0 and c["2016"][0] < 0 < c["2016"][1] and all(r[0] > 0 for s, r in c.items() if s > "2016")
    assert min(KIND["rural places"][k]["mean"] for k in NAMES) == KIND["rural places"]["path_only"]["mean"] and FAR["5000"]["tool"] > FAR["5000"]["council"]


def test_the_settings_in_the_method_are_those_of_the_tool():
    assert M["settings"] == {"places": tool.PLACES, "even": tool.EVEN, "region": tool.REGION, "deprivation": tool.POOR, "council": tool.COUNCIL}
    # written out as squares in step 2: 1, 0.25, and 0.5 / 10 squared times a difference squared
    t = flat(METHOD)
    assert f"plus {tool.REGION**2:g} if they are in different regions, plus {tool.COUNCIL**2:g} if they are in different councils" in t
    assert f"plus the squared difference in the deprivation score times {(tool.POOR / 10) ** 2:g}." in t


def test_what_is_left_of_a_change_in_a_whole_council():
    few = json.loads((ROOT / "results/few.json").read_text())
    names = {"0": "None", "1": "One", "2": "Two", "3": "Three", "4": "Four", "5 to 9": "Five to nine", "10 or more": "Ten or more"}
    whole = lambda x: round(100 * x) + 0  # noqa: E731
    for k, d in few.items():
        v = d.get("every_start", d["start_2023"])
        assert rows(METHOD, names[k]) == [[f"{d['neighbourhoods']:,}", str(d["listed"]), f"{whole(v['middle'])}%", f"{whole(v['lowest'])}% to {whole(v['highest'])}%"]]
    assert sum(d["neighbourhoods"] for d in few.values()) == M["neighbourhoods"]
    assert tool.STAYS == {int(k): (whole(few[k]["every_start"]["lowest"]), whole(few[k]["every_start"]["highest"])) for k in "1234"}
    r = {k: f"{a}% to {b}%" for k, (a, b) in tool.STAYS.items()}
    assert f"With only one, {r[1]} of the change stayed. With two it was {r[2]}, with three {r[3]}, and with four {r[4]}. That is the case for {sum(few[k]['neighbourhoods'] for k in '1234')} of {M['neighbourhoods']:,} neighbourhoods, and {sum(few[k]['listed'] for k in '1234')} of them are on a list. For another {few['0']['neighbourhoods']} none can be used" in flat(README)


def test_what_is_said_of_the_pride_places_beside_the_closer_rivals():
    way, near = PRIDE["methods"], PRIDE["against"]
    fit, council = near["fit"], near["council"]
    assert f"its mean gap was {three(way['tool']['mean'])}, against {three(way['fit']['mean'])} for the straight-line fit ({fit['smaller_by']}% smaller, 95% range {to(fit['range'])}) and {three(way['council']['mean'])} for the rest of the council ({council['smaller_by']}% smaller, {to(council['range'])})." in flat(README)
    assert f"It was {fit['smaller_by']}% smaller than that of the fit (95% range {to(fit['range'])}) and {council['smaller_by']}% smaller than that of the rest of the council ({to(council['range'])})" in flat(METHOD)
    assert fit["range"][0] < 0 and council["range"][0] < 0  # "not clearly better than either"


def test_the_count_more_than_doubled_in_the_pandemic():
    assert E["highest_in_the_pandemic"] > 2 * E["february_2020"]


def test_the_example_in_the_readme():
    a = tool.compare("Hebden Bridge, Calderdale", 2023)
    for y in a["years"][:3]:
        line = f"{y['year']:<16}{y['area']:>10.2f}{y['comparison']:>12.2f}{y['gap']:>+8.2f}{y['limit']:>8.2f}{'yes' if y['over_the_limit'] else 'no':>10}{y['gap_in_claimants']:>+8,}   {y['made_up_with_a_gap_as_large']} of {y['made_up']}"
        assert " ".join(line.split()) in flat(README)
    assert [y["over_the_limit"] for y in a["years"][:3]] == [True, True, False]  # "Two years over the limit, and then not."


def test_the_page():
    assert "%%" not in PAGE and "of C.compare" not in PAGE and "style.display='none';const o" not in PAGE  # no check left in it
    for v in (f"{E['limit_quarters']['3'][1]:.2f} points", f"{AGAINST['region_tenth']['smaller_by']:.1f}% closer", f"{LIMIT['crossed_once_in_three_years']:.0%}", *(three(WAY[k]["mean"]) for k in NAMES), "in both of the last two years on the same side"):
        assert v in PAGE
    assert tool.NOT_PROOF in PAGE


def test_nobody_is_told_that_a_scheme_worked():
    """The words may only stand in a sentence that says it cannot be said."""
    texts = [README, METHOD, PAGE[: PAGE.index("<script")] if "<script" in PAGE else PAGE]
    a = tool.compare("Hebden Bridge, Calderdale", 2023)
    texts += [a["finding"], *a["read_this"], tool.plan("Hebden Bridge, Calderdale")["finding"]]
    for t in texts:
        for s in re.split(r"(?<=[.!?])\s", flat(re.sub(r"<[^>]+>", " ", t))):
            if re.search(r"\b(worked(?! out)|failed|success\w*|thanks to|because of the scheme|effect of)\b", s) and "did not work" not in s:
                assert re.search(r"\b(cannot|must not|does not|never)\b", s), s


def test_no_long_dashes():
    for f in ("README.md", "docs/METHOD.md", "DATA-LICENCES.md", "CITATION.cff"):
        assert not re.search("[\u2013\u2014]", (ROOT / f).read_text(encoding="utf-8")), f
