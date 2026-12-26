# Method

## The question

An area has a scheme that began in year S. What would its claimant count have been without it? Nobody can see that. What we can do is make a line from places that were like it before S, and measure how far such lines usually are from the truth where no scheme is known. That second number is the main result. A gap smaller than that says nothing.

## Data

- **The count:** people on Universal Credit who are required to look for work, or on Jobseeker's Allowance, by small census area (LSOA) and month, January 2013 to November 2026, from Nomis. Small areas are published in multiples of 5.
- **The rate:** the count divided by residents aged 16 to 64 at the middle of the same year. For 2026 we use mid-2025, the newest there is. We take the mean of the months of each quarter.
- **One border for all years.** Nomis gives the count for the small areas of the 2011 census until December 2025, and for those of the 2021 census from January 2026. The census office split, merged or redrew some of them. We put all pieces together that touch each other in its look-up. That gives 32,744 areas. The count for England shows no jump where the borders change: 3.85 in 100 in December 2025 and 3.87 in January 2026.
- **Neighbourhoods:** the 6,856 middle-sized census areas (MSOA) of 2021, with the names of the House of Commons Library. 38 of our small areas have pieces in two neighbourhoods and are counted in the one with most pieces.
- **Listed places:** 101 Town Deal towns and 58 English towns of Pride in Place phase 1, as built-up areas, and the 186 neighbourhoods of phase 2 and its extension. Any neighbourhood with a small area on a list is out of the comparison for all years. That leaves 5,589 of 6,856. A town's built-up area can be larger or smaller than the area of its scheme.
- **Deprivation:** the index of 2019, spread to our areas by residents. It rests on figures from about 2015 and 2016. For the earliest start years it knows a little of the future. That helps every method that uses it, the simple one included.

## The comparison line

1. **Leave out** listed neighbourhoods, those that share ground with the area, and those with their centre within 2 km, because a scheme next door may spill over. They have no part in any of the steps below.
2. **Pick 50 places like it.** The distance between two places is the mean squared difference of their quarterly rates before S, plus 1 if they are in different regions, plus 1 if they are in different councils, plus the squared difference in the deprivation score times 0.0025.
3. **Weigh them** so that their mix comes nearest to the area on the same measures. Weights cannot be negative and add to one. A term pulls them towards equal weights, so that a few places do not carry it all.
4. **Put the mix right.** A straight-line fit (ridge) over the other places, up to 5,589, says what the rate of a place becomes after S, from its path before S, its region, council and deprivation. It is learned again for each area, without the places of step 1. So nothing that happened in the area itself after S is in its comparison: if its count goes up by 1 point after S, the gap grows by 1 point. The comparison line is the fitted line of the area, plus the weighted mean of how far the 50 places went from their own fitted lines. This is known as an augmented synthetic control.

Before S the picture shows the mix of the 50 places, moved up or down so that its last year agrees with the area. That part of the line is only there to look at.

The sums can put the line below nought where few people claim. No count can be that low, so the tool gives no answer if it happens for a whole year.

## How big a gap has to be

We drew 3,000 made-up neighbourhoods in 148 councils: a random small area, and the nearest ones in the same council until there were between 1,000 and 12,000 people aged 16 to 64. No listed places are in them. For every start year from 2015 to 2026 each one was treated like a real area, and its gap was kept for every year after the start.

For an area of yours the tool takes the 300 with the nearest level and size (both on a log scale) in the year before S. The limit for a year is the gap that nine in ten of them stayed under, up or down. Some of them can share ground with your area, so a real change there can be in its own limit. That is a small part: 2 of the 3,000 share ground with the middle neighbourhood of those councils, and 13 at most.

## How the settings were chosen

The councils were divided at random: 148 to choose on and 148 for the test. We chose on 1,500 made-up neighbourhoods in the first half, with start years 2016 to 2020, so on nothing after 2022. We wrote the plan down first. We then changed it three times, each time before the test was opened.

| Round | What we tried | Best mean gap |
|---|---|---|
| 1, as planned | England 0.584, rest of council 0.393, same region and deprivation tenth 0.356, same level in the year before 0.462, nearest past paths 0.403, weighted mix of nearest past paths 0.387, straight-line fit 0.346 | 0.346 |
| 2 | places that are also in the same region or council and about as deprived | 0.298 |
| 3 | a wider choice of the same: 0.291. A rival that knows council and deprivation but nothing about the path: 0.323. The fit with council and deprivation: 0.291 | 0.291 |
| 4 | the mix put right by the fit | 0.275 |

The planned idea, matching on the past path alone, lost to the simple method in round 1. Our rule was to take the simplest method within 2% of the best. No simpler one came that near: the fit alone was 5.8% behind. `results/choosing.json` holds the score of everything we tried.

**A fault that we repaired after the first test.** In the first version the straight-line fit was learned over all places at once. So the later counts of the area itself were in it, and part of a real change was taken out of the gap. In the middle neighbourhood 2% of a change was lost, in 106 of 5,589 more than a tenth, and in the worst case 65%. The worst cases were in councils with only one neighbourhood that is not on a list, such as Darlington. The same fault was in the test and made the scores too good. An independent review before publication found it. We repaired it and chose all settings again with the same rule, on the choosing councils only. One setting changed: another council now counts for 1 in step 2, and not for 0.25.

## The test

3,000 made-up neighbourhoods in the 148 other councils. Main test: S = 2023, years 2023 to 2025.

**These councils had been scored once before, with the fault.** So this is not a first look at them. No setting was changed because of a test score. The first version had 0.288 for the tool and 0.288 for the fit alone. With the repair they have 0.299 and 0.310. With the repair and the first setting for the council, the tool has 0.300.

- Mean gap of the tool 0.299, middle 0.203, nine in ten under 0.654. Region and tenth: 0.345, 0.229 and 0.748.
- The tool's mean gap is 13.3% smaller than that of region and tenth (95% range 9.9% to 16.3%, by drawing the councils again 2,000 times), 5.1% smaller than that of the rest of the council (2.3% to 7.4%), 12.1% smaller than with the same council and deprivation and nothing about the path (9.4% to 14.5%).
- **Against the straight-line fit alone it is 3.5% smaller (0.7% to 6.9%).** The fit has the same facts and names no places. Over the twelve start years the tool was between 0.5% worse and 8.3% better. It was better beyond the scatter for every start but 2026.
- **Against the rest of the council** it was worse beyond the scatter for a start in 2015 (2.3%, range 0.2% to 5.0%), and level with it for 2016. For every later start it was better beyond the scatter.
- London: 0.346 against 0.408 for region and tenth. Other towns and cities: 0.307 against 0.355. Rural places: 0.212 against 0.226. In rural places a plain mix of places with the same past path had 0.209, a little better than the tool.
- With 20 other divisions of the councils and other made-up neighbourhoods the gain over region and tenth was 6.4% to 16.3%, over the rest of the council -1.0% to 7.8%, and over the fit 2.0% to 6.8%. These divisions mix councils that we chose on with others, so they show the scatter and are not a new test.
- With no distance to neighbours the mean gap is 0.290, with 5 km instead of 2 km 0.322. So a good part of the accuracy comes from places near by. With 5 km the tool is no better than the rest of the council with no distance rule (0.315). If listed places are let in, it is 0.301.
- On average 70% of the weight is in the same council and 98% in the same region, and 21 places have a weight of 1% or more.
- **A change in a whole council.** We added 1 point to every place of a council after S, for 1,000 of the test neighbourhoods. In the middle case 0.01 points were left in the gap, and in eight of ten between 0.00 and 0.03. Where no other place of the council can be used, all of it is left.
- **Where few places of the council can be used, a part is left.** We did the same sum with every neighbourhood of England as the area, by how many others of its council can be used (`scripts/few.py`, `results/few.json`). The table has every start year for none to four, and a start in 2023 with 300 neighbourhoods drawn at random for the last two rows. The tool gives these ranges up to four.

| Others of the council that can be used | Neighbourhoods | Of them on a list | Left in the gap, middle | Lowest and highest |
|---|---|---|---|---|
| None | 229 | 224 | 100% | 100% to 100% |
| One | 54 | 43 | 27% | 23% to 36% |
| Two | 57 | 50 | 15% | 10% to 22% |
| Three | 79 | 49 | 11% | 6% to 16% |
| Four | 85 | 28 | 6% | 4% to 12% |
| Five to nine | 852 | 251 | 3% | 1% to 10% |
| Ten or more | 5,500 | 622 | 1% | 0% to 5% |

- In 10 of 36,000 comparisons (all start years) the line was below nought for a year or more. They count in the scores. The tool gives no answer there.

**The limit.** Built to hold 90%, it held 88.3% (95% range 86.4% to 90.1%). Over all start years and years it held 88.2%.

| Made-up neighbourhoods | Stayed under | 95% range |
|---|---|---|
| London | 88.0% | 84.3% to 91.4% |
| Other towns and cities | 87.8% | 85.2% to 90.2% |
| Rural places | 90.9% | 88.8% to 93.0% |
| The third with the fewest claimants | 91.3% | 89.5% to 92.8% |
| The middle third | 88.5% | 86.7% to 90.3% |
| The third with the most claimants | 85.3% | 81.8% to 89.1% |
| 186 real Pride in Place neighbourhoods, before the money | 83.5% | 79.4% to 87.4% |

The Pride in Place neighbourhoods were chosen for deprivation, and their middle rate before 2023 was 6.8 in 100. The tool's mean gap there was 0.457, against 0.572 for region and tenth and 0.461 for the fit. It was 0.9% smaller than that of the fit (95% range -3.3% to 5.3%) and 8.2% smaller than that of the rest of the council (-0.9% to 16.4%), so there it is not clearly better than either. We did not widen the limit after we saw this. The tool gives the figure in every answer for such places instead.

24% of the made-up neighbourhoods in the test went over the limit in at least one of the three years. 7% did so in both 2024 and 2025 on the same side.

## What the test does not show

- **That a gap has a cause.** The test measures how far the line is out where nothing is known. It cannot say what a gap over the limit comes from.
- **That no made-up neighbourhood had a scheme.** Only the listed ones are out. If some had others, the limits are a little too wide.
- **The next years.** The limits come from past ones. A start just before a shock like 2020 has limits about twice as wide.
- **Areas unlike the made-up ones:** in several pieces, over a council border, or chosen because their count had just been very high or low. Such places tend to move back towards the usual. The comparison takes out part of that, and we did not test how much.

## Checks in the repo

`tests/` compares 24 areas with the gaps of the test, and every number in this file and the README with `results/`. `scripts/check_page.py` compares the page's own sums and words with the tool in a browser.
