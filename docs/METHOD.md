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

For an area of yours the tool takes the 300 with the nearest level and size (both on a log scale) in the year before S. The limit for a year is the gap that nine in ten of them stayed under, up or down.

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

- Mean gap of the tool 0.288, middle 0.194, nine in ten under 0.635. Region and tenth: 0.345, 0.229 and 0.748.
- The tool's mean gap is 16.5% smaller than that of region and tenth (95% range 13.2% to 19.2%, by drawing the councils again 2,000 times), 8.6% smaller than that of the rest of the council (5.9% to 10.8%), 15.3% smaller than with the same council and deprivation and nothing about the path (13.0% to 17.4%).
- **Against the straight-line fit alone it is 0.0% smaller (-2.9% to 3.2%).** The fit has the same facts. So the named places add no accuracy. Over the twelve start years the tool was between 3.5% worse and 2.7% better. It was worse beyond the scatter for 2025 (2.7%, range 0.8% to 3.9%) and 2026 (3.5%, range 1.9% to 4.8%), and better beyond it for 2016 only.
- London: 0.337 against 0.408 for region and tenth. Other towns and cities: 0.295 against 0.355. Rural places: 0.205 against 0.226.
- With 20 other divisions of the councils and other made-up neighbourhoods the gain over region and tenth was 10.5% to 19.6%, and over the fit -1.5% to 4.3%. These divisions mix councils that we chose on with others, so they show the scatter and are not a new test.
- With no distance to neighbours the mean gap is 0.283, with 5 km instead of 2 km 0.294. If listed places are let in, it is 0.291.
- On average 53% of the weight is in the same council and 98% in the same region, and 21 places have a weight of 1% or more.

**The limit.** Built to hold 90%, it held 88.1% (95% range 85.9% to 89.9%). Over all start years and years it held 88.3%.

| Made-up neighbourhoods | Stayed under | 95% range |
|---|---|---|
| London | 87.8% | 84.4% to 90.7% |
| Other towns and cities | 87.6% | 84.8% to 90.2% |
| Rural places | 90.3% | 88.1% to 92.4% |
| The third with the fewest claimants | 91.0% | 89.4% to 92.6% |
| The middle third | 88.2% | 86.5% to 90.0% |
| The third with the most claimants | 85.0% | 80.9% to 89.3% |
| 186 real Pride in Place neighbourhoods, before the money | 82.6% | 78.5% to 86.5% |

The Pride in Place neighbourhoods were chosen for deprivation, and their middle rate before 2023 was 6.8 in 100. The tool's mean gap there was 0.451, against 0.572 for region and tenth and 0.448 for the fit. We did not widen the limit after we saw this. The tool gives the figure in every answer for such places instead.

24% of the made-up neighbourhoods in the test went over the limit in at least one of the three years. 7% did so in both 2024 and 2025 on the same side.

## What the test does not show

- **That a gap has a cause.** The test measures how far the line is out where nothing is known. It cannot say what a gap over the limit comes from.
- **That no made-up neighbourhood had a scheme.** Only the listed ones are out. If some had others, the limits are a little too wide.
- **The next years.** The limits come from past ones. A start just before a shock like 2020 has limits about twice as wide.
- **Areas unlike the made-up ones:** in several pieces, over a council border, or chosen because their count had just been very high or low. Such places tend to move back towards the usual. The comparison takes out part of that, and we did not test how much.

## Checks in the repo

`tests/` compares 24 areas with the gaps of the test, and every number in this file and the README with `results/`. `scripts/check_page.py` compares the page's own sums and words with the tool in a browser.
