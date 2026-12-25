# Data, licences and attribution

The code is Apache 2.0. The tables in `data/` are derived from the open data below and are published under the same terms as their sources, which allow commercial use with attribution. None needs an account or a key.

| Data | Publisher | Licence, in its publisher's words | Used for |
|---|---|---|---|
| [Claimant count by sex and age](https://www.nomisweb.co.uk/datasets/ucjsa), small areas, each month from January 2013 to November 2026 | Office for National Statistics, through Nomis | ONS material may be re-used "whether commercially or privately", "subject to the conditions of the OGL" ([Nomis](https://www.nomisweb.co.uk/home/copyright.asp)) | the count itself |
| [Population estimates, small areas](https://www.nomisweb.co.uk/datasets/pestoa2021), residents aged 16 to 64, mid-2013 to mid-2025 | Office for National Statistics, through Nomis | the same terms | claimants in 100 residents, and the size of an area |
| [Small area look-ups](https://geoportal.statistics.gov.uk/): 2011 to 2021, to built-up area and region, to council (2026), and the rural and urban class of 2021 | Office for National Statistics | "Lookup products are supplied under the Open Government Licence" ([ONS](https://www.ons.gov.uk/methodology/geography/licences)) | areas with one border in all years, and the lists of towns |
| [ONS Postcode Directory](https://www.arcgis.com/home/item.html?id=c30935856807445cb57da840abf54b29), November 2026 | Office for National Statistics | postcode products "are subject to the Open Government Licence" ([ONS](https://www.ons.gov.uk/methodology/geography/licences)). No Northern Ireland postcode is used | which small area a postcode is in, and where people live in it |
| [English Indices of Deprivation 2019](https://www.gov.uk/government/statistics/english-indices-of-deprivation-2019), File 7 | Ministry of Housing, Communities and Local Government | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/), as for all content on GOV.UK "except where otherwise stated" | how deprived a place is |
| [MSOA Names 2.3](https://houseofcommonslibrary.github.io/msoanames/) | House of Commons Library | "published under the [Open Parliament Licence](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/)" | the names of neighbourhoods |
| [Town Deals: full list of 101 offers](https://www.gov.uk/government/publications/town-deals-full-list-of-101-offers) | Ministry of Housing, Communities and Local Government | Open Government Licence v3.0, as above | places kept out of the comparison |
| Pride in Place, selection notes of [phase 1](https://www.gov.uk/government/publications/pride-in-place-programme-phase-1-place-selection-methodology-note), [phase 2](https://www.gov.uk/government/publications/pride-in-place-programme-place-selection-methodology-note) and its [40 more places](https://www.gov.uk/government/publications/pride-in-place-programme-phase-2-expansion-place-selection-methodology-note) | Ministry of Housing, Communities and Local Government | Open Government Licence v3.0, as above | places kept out of the comparison, and one of the tests |

Attribution to keep if you reuse the tables:

> Source: Office for National Statistics and Ministry of Housing, Communities and Local Government, licensed under the Open Government Licence v3.0. Contains Parliamentary information licensed under the Open Parliament Licence v3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.

The demo page draws its background from OpenStreetMap tiles, © OpenStreetMap contributors. No OpenStreetMap data is in the tables or the results.

## Where the build looks for the downloads

```
claimants/   one file for each month, written by scripts/fetch_counts.py
*.parquet, *.csv, *.html, onspd.zip   written by scripts/fetch_counts.py and scripts/fetch_areas.py
work/        written by the scripts that follow
```

The count was downloaded in December 2026. Counts and populations can be revised, so a later download can differ a little. Counts of small areas are published as multiples of 5.
