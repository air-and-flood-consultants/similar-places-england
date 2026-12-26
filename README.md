# similar-places-england

**Has our neighbourhood moved away from places that were like it, and how big must a gap be before it says anything?**

Regeneration officers and neighbourhood boards are asked what their money changed. They have a boundary of their own, few figures from the years before, and nothing fair to set beside it. In Lincoln, the [evaluation of Birchwood Big Local](https://www.lincoln.gov.uk/downloads/file/2066/birchwood-big-local-critical-friend-evaluation-february-2026), a partnership run by residents of one neighbourhood, names "limited baseline data and the absence of formal outcome monitoring" as a reason to read its findings with care.

Much larger funds have a problem of the same kind. The [evaluators of the Local Growth Fund](https://www.gov.uk/government/publications/local-growth-fund-and-getting-building-fund-final-feasibility-assessment/local-growth-fund-and-getting-building-fund-final-feasibility-assessment-executive-summary) wrote in 2025 of "the lack of a suitable area-level counterfactual (since all areas received funding)". Their areas were whole Local Enterprise Partnerships, far larger than a neighbourhood. This tool is for neighbourhoods and does not solve their problem.

Choose a neighbourhood in England, or put one together from small census areas, and give the first year of the scheme. The tool draws the claimant count of the area beside a line made from places that were like it before that year. Then it says how big a gap has to be before it is larger than what happens anyway.

- A **regeneration officer** writes the baseline and the yearly report for a neighbourhood board, such as one under Pride in Place.
- A **parish council or neighbourhood forum** checks whether its area is falling behind places that started like it.
- A **developer or consultant** checks a claim that an area "has done better since".

**It does not show why a place moved. It cannot say that a scheme worked or failed.** A gap can come from a new estate, a closed factory or a change at one jobcentre.

[Open the demo map](https://air-and-flood-consultants.github.io/similar-places-england/) · [Method](docs/METHOD.md) · [Data and licences](DATA-LICENCES.md)

## What we found

All figures are points: claimants in 100 residents aged 16 to 64. In 2026 England has 3.96.

- **A scheme has to move the claimant count a long way before it shows.** In the middle neighbourhood of England the gap has to be over 0.57 points in the third year, for a start in 2023. That is about 29 people, or 19% of its claimants. Only then is it larger than the gap that nine in ten made-up neighbourhoods had with no known scheme.
- **The years matter more than the place.** For a place with 4 claimants in 100 and 5,000 residents aged 16 to 64, the limit in the third year is 0.73 for a start in 2023. Over the start years 2015 to 2023 it runs from 0.48 to 1.45. The widest is a start in 2019, just before the pandemic.
- **One year over the limit says little.** 24% of made-up neighbourhoods went over it at least once in three years. Only 7% did so in both of the last two years on the same side.
- **Matching places on their past path alone did not work.** We expected it to. On the councils we used for choosing, it did worse than a plain average of areas in the same region and deprivation tenth (0.387 against 0.356). It got better once the places also had to be near, about as deprived, and put right by a straight-line fit.

## How good is it?

We drew 3,000 made-up neighbourhoods in 148 councils held back from every choice. No scheme is known in them, so a good comparison should have no gap. Start year 2023, scored on 2023 to 2025:

| Comparison | Mean gap | Nine in ten were under |
|---|---|---|
| England's change | 0.380 | 0.840 |
| Places with the same past path, nothing else | 0.350 | 0.764 |
| Average of the same region and deprivation tenth | 0.345 | 0.748 |
| Same council and as deprived, nothing about the past path | 0.340 | 0.739 |
| The places most like it, not put right by the fit | 0.319 | 0.691 |
| Rest of the council | 0.315 | 0.695 |
| **Straight-line fit that names no places** | **0.288** | **0.636** |
| **This tool** | **0.288** | **0.635** |

- **A straight-line fit that names no places does as well as this tool.** It uses the same facts: the past path, region, council and deprivation. The named places add nothing to the score, and for starts in 2025 and 2026 the fit alone was a little better (0.225 against 0.231, and 0.173 against 0.179). The tool keeps them because an officer can look at them and say whether they are a fair match.
- **The mean gap is 16.5% smaller than with the same region and deprivation tenth** (95% range 13.2% to 19.2%). It was smaller for every start year from 2015 to 2026, and with 20 other draws of councils and neighbourhoods it was 10.5% to 19.6% smaller.
- **The rest of the council is a good simple method in calm years.** The tool's mean gap is 8.6% smaller. For starts in 2015 to 2017 the two are close.
- **The limit is a little too low.** It was built so that 90% of neighbourhoods stay under it. In the test 88.1% did (95% range 85.9% to 89.9%). In the third with the most claimants it was 85.0%.
- **In real Pride in Place neighbourhoods it held less often.** We took the 186 of phase 2 as if a scheme had begun in 2023, before any of that money came. 82.6% stayed under the limit. So in such places do not lean on a gap that is only just over. The tool says so in every answer there.

The same test for other start years, mean gap in the first three years:

| Start year | This tool | Same region and tenth | Rest of the council | Straight-line fit |
|---|---|---|---|---|
| 2016, as Universal Credit spreads | 0.183 | 0.249 | 0.193 | 0.188 |
| 2018, runs into the pandemic | 0.269 | 0.358 | 0.414 | 0.271 |
| 2020, the pandemic | 0.387 | 0.530 | 0.637 | 0.392 |
| 2022, after it | 0.264 | 0.410 | 0.300 | 0.264 |
| 2023, the main test | 0.288 | 0.345 | 0.315 | 0.288 |

## Use it

Not a programmer? The [demo map](https://air-and-flood-consultants.github.io/similar-places-england/) needs nothing installed. Choose a council and a neighbourhood, or tap small areas on the map to put your own together. Leave the start year out to see how big a change would have to be.

The rest is for whoever looks after your data. You need [Python](https://www.python.org/downloads/) 3.10 or later. Open a terminal (Terminal on a Mac, PowerShell on Windows) and type these lines one at a time. They make a folder called `places` and put the tool in it.

On a Mac:

```bash
python3 -m venv places
places/bin/python -m pip install https://github.com/air-and-flood-consultants/similar-places-england/archive/refs/heads/main.zip
places/bin/similar-places compare "Hebden Bridge, Calderdale" --start 2023
```

On Windows:

```powershell
py -m venv places
places\Scripts\python -m pip install https://github.com/air-and-flood-consultants/similar-places-england/archive/refs/heads/main.zip
places\Scripts\similar-places compare "Hebden Bridge, Calderdale" --start 2023
```

2023 is only an example here, not the start of a scheme we know of. The answer has these lines in it:

```text
  Year             this area  comparison     gap   limit  over it?  people   made-up places with a gap as large
  2023                  2.20        2.60   -0.39    0.28       yes     -22   12 of 300
  2024                  2.40        2.98   -0.58    0.43       yes     -32   6 of 300
  2025                  2.50        2.77   -0.27    0.49        no     -15   103 of 300
```

Two years over the limit, and then not. That is why one good year should not go in a headline. Gaps are worked out before rounding.

The examples below leave out the `places/bin/` or `places\Scripts\` in front.

**Before the scheme starts:** how big would a change have to be to show?

```bash
similar-places plan "Hebden Bridge, Calderdale"
```

**Your own boundary.** Give small areas (codes that start with E01), full postcodes, or a border drawn in QGIS or a web map and saved as GeoJSON. A postcode stands for the whole small area it is in, about 1,600 people:

```bash
similar-places compare E01010881 E01010882 E01010883 --start 2023
similar-places compare --boundary our-area.geojson --start 2023
```

**A note of about two pages for the board**, and a spreadsheet with the caution in every row:

```bash
similar-places compare "Hebden Bridge, Calderdale" --start 2023 --note note.html --csv years.csv
```

**The names and codes in a council:**

```bash
similar-places find Calderdale
```

Add `--json` to get every number.

### With an AI assistant

The same three questions are available to Claude, ChatGPT and other assistants that can use tools through the Model Context Protocol (MCP), the common way to plug a program into an assistant. Install with the extra part, then add a local server that runs `similar-places-mcp` from the same folder:

```bash
places/bin/python -m pip install "similar-places-england[mcp] @ https://github.com/air-and-flood-consultants/similar-places-england/archive/refs/heads/main.zip"
```

## What is new here

The method is not new. It is known as an augmented synthetic control. Researchers have set scheme areas beside matched ones before, as in this study of the [Neighbourhood Management Pathfinders](https://eprints.whiterose.ac.uk/id/eprint/193663/3/Evaluating%20area%20based%20policies%20using%20secondary%20data%20the%20neighbourhood%20management%20pathfinders%20programme.pdf), and have used synthetic controls with made-up cases, as in this one of a [technology cluster in London](https://discovery-pp.ucl.ac.uk/id/eprint/10111525/3/Nathan_tc_final_author_version.pdf). We found no open tool that does it for any neighbourhood boundary in England and says how big a gap has to be.

- [ONS statistical nearest neighbours](https://www.ons.gov.uk/peoplepopulationandcommunity/wellbeing/methodologies/clusteringsimilarlocalauthoritiesandstatisticalnearestneighboursintheuk) and the [Local Government Outcomes model](https://www.gov.uk/government/publications/local-outcomes-framework/local-government-outcomes-statistical-neighbours-model) find similar places for whole councils.
- The government's [neighbourhood data packs](https://www.gov.uk/guidance/plan-for-neighbourhoods-data-packs) sum up public data for the 75 places chosen first, to show what they need.
- [OCSI](https://ocsi.uk/consultancy/pride-in-place-analysis/) offers a paid service for Pride in Place areas.

If you know of another open tool, please open an issue and we will link to it.

## Limits

- **It measures one thing.** The claimant count is people on Universal Credit who are required to look for work, or on Jobseeker's Allowance. Many schemes are about other things. Pride in a place, health, crime, shops and house prices are not in it.
- **A gap under the limit does not show that nothing changed.** It shows that this count cannot tell.
- **The count changed its meaning.** Universal Credit asks more people to look for work than the benefit before it, and reached jobcentres at different times between 2016 and 2018. In the pandemic the count more than doubled. Both can make a gap.
- **About half of the comparison is in the same council** (53% by weight on average, at least 2 km away). A change that touched the whole council is partly taken out of the gap. Where every neighbourhood of a council is on a list of schemes, none of them is used, and the tool says so.
- **Schemes we do not know of.** Neighbourhoods touched by the Town Deals or either phase of Pride in Place are never used for comparison: 1,267 of 6,856. Many other schemes have no open list with borders. Big Local is one, so some of its areas can be in a comparison.
- **Small places jump about.** The tool answers for 1,000 to 13,000 residents aged 16 to 64, as in the test. It says no outside that, and where there are more or fewer claimants than any made-up neighbourhood had.
- **Tested on neighbourhoods in one piece inside one council.** For others it answers with a warning.
- **Residents are estimates.** New homes or students can move the rate without any change for the people who were there. The tool warns where the number of residents changed by more than 15%.
- **Some small areas are joined.** The census of 2021 split or redrew some. The tool puts the pieces back together: 32,744 areas instead of 33,755. If yours is one of them, the answer is for the whole.
- **The last year is January to November 2026.** England only.

## Rebuild it

`data/` holds the small tables the tool needs. To build them again, download this repo, open a terminal in its folder and give `<folder>` as a full path outside it. About 310 MB is downloaded. Allow an hour, most of it waiting for Nomis.

```bash
python -m pip install -e ".[build,mcp,test]"
python scripts/fetch_counts.py --raw <folder>
python scripts/fetch_areas.py --raw <folder>
python scripts/build_series.py --raw <folder>
python scripts/score.py --raw <folder> --set choose
python scripts/score.py --raw <folder> --set test
python scripts/score.py --raw <folder> --set listed --first 2023 --last 2023
python scripts/score.py --raw <folder> --set test --listed-too --first 2023 --last 2023
python scripts/build_data.py --raw <folder>
python scripts/evaluate.py --raw <folder>
python scripts/make_map.py
python -m pytest
```

`scripts/choose.py` and `scripts/robust.py` repeat how the settings were chosen and the checks with other draws.

## Licence

Code: Apache 2.0. Data: Open Government Licence v3.0 and Open Parliament Licence v3.0, see [DATA-LICENCES.md](DATA-LICENCES.md). Made by [Air & Flood Consultants](https://www.airandfloodconsultants.co.uk).
