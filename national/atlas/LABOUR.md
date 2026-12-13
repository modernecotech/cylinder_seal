# Work and household services across Iraq

[Atlas](README.md) · [Local observations](labour.csv) · [Conversions](../engine/geography/labour.py) · [Checks](test_labour.py)

A household can have an improved source of drinking water while relying on a treatment station. In Basra, 90.1% of households reported a reverse-osmosis station as their main drinking source and 5.0% reported a public pipe at home. Counting only the latter would miss much of the local supply system. Neither indicator measures whether the water was safe every day. See [IHSES3 table 4-16, p. 94][water].

## How to read the figures

The [Iraq Household Socio-Economic Survey, third round][ihses] supplies the main observations. Iraq’s Commission of Statistics and GIS and the Kurdistan Region Statistics Office conducted the survey in 2023–24. The 2026 Arabic tables report calls the round **2024**. Fieldwork began on 15 July 2023 and covered 12 months. The design targeted 24,624 households. The tables report a sample of 21,582 across the 18 areas, including 935 in Duhok and 1,400 in Baghdad. These are sample counts. Estimating national rates requires survey weights and the appropriate denominators. See [design and fieldwork, pp. 2–8][design] and [table 1-1, p. 24][sample].

The CSV holds published survey estimates. A column ending in `_pct` is a percentage. `atlas.labour.load()` removes this suffix and returns fractions. It converts thousands of Iraqi dinars to IQD. Empty cells and derived quantities missing any input return `None`. A printed zero remains zero. The loader joins by [area name](../inputs/governorates.csv), including Babil for Babylon and Qadisiyah for Al-Qadisiyah. It preserves the survey geography. The 2021 data combine Sulaymaniyah and Halabja. No estimate is assigned to Halabja separately.

### Work and income in 2023–24

| Field or group | Population and measure | Table and printed page |
|---|---|---|
| `participation`, `unemployment`, male and female series | Participation among people aged 15+. Unemployment among labour force participants aged 15+. Each sex has its own denominator. | [7-4, p. 237][ihses] |
| `hours`, `hours_90plus_share` | Mean usual weekly hours in the main job among employed people aged 15+ and their share working at least 90 hours there | [7-13, p. 247][hours] |
| `work_days_week`, `work_weeks_month`, `work_months_year` | Separate averages among those employed. Multiplying averages to estimate annual time introduces an assumption about their joint distribution. | [7-13, p. 247][hours] |
| `agriculture_share`, `manufacturing_share`, `utilities_share`, `construction_share`, `education_share`, `health_social_share` | Selected main activities among employed people aged 15+. Agriculture includes forestry, hunting and fishing. Utilities include electricity, gas and water. | [7-11, pp. 244–245][activity] |
| `government_share`, `public_share`, `private_share` | Main job sector among employed people aged 15+. Government and public are distinct columns. The three shown omit cooperatives, households, other organisations and unspecified responses. | [7-14, p. 248][sector] |
| `income_person_iqd_month`, `income_household_iqd_month` | Average monthly income per person and per household. Includes more than wages. | [8-1, p. 261][income] |
| `spend_person_iqd_month`, `food_person_iqd_month` | Average monthly spending per person at market prices, total and food including non-alcoholic drinks | [10-1, p. 296][spend] |

The derived `employment_ratio` multiplies participation by one minus unemployment. For Baghdad the rounded rates give 36.9% × 87.7% ≈ 32.4% of people aged 15+ employed. Applying that ratio to all residents would wrongly include children under 15 in the denominator. Time spent in care, volunteering and other jobs lies outside the main-job hours measure. Income and expenditure differ in coverage and recall. Their difference cannot establish how much households borrowed or needed.

**Check Duhok before relying on weekly hours.** The detailed tables give 63.7 hours, with 15.9% reporting at least 90 hours, against 43.3 hours and 2.8% nationally. The [Ministry of Planning summary, p. 31][summary] gives 63.6 for Duhok and also differs slightly on some participation rates. The atlas consistently uses the full tables, preserves the outlier and makes no inference about why it occurred.

### Household services in 2023–24

- [Table 4-16, p. 94][water] describes the household's main source of drinking water. `piped_drinking_share` adds the indoor and courtyard public-network categories. `improved_drinking_share` is the survey’s broader classification and `ro_drinking_share` isolates treatment stations. Households can have a pipe and rely on another source.
- [Table 4-28, pp. 106–108][grid] gives the household distribution by source and hours. [Question 434, p. 563][q434] asks for average hours per day over the preceding seven days. The public grid bands cover nonusers, 1–2, 3–4, 5–7, 8–11, 12–15, 16–19, 20–23 and 24 hours. `grid_24h_share` reports the last category. Shared and private generator shares equal one minus non-use for each source. Sources can overlap.
- **Estimated** `grid_hours_day` weights the published band midpoints by their household percentages and divides by their rounded sum. Nonusers enter at zero. `grid_hours_low` and `grid_hours_high` substitute the printed endpoints. These are sensitivity cases because responses may include fractional hours and the tables round percentages. They cannot provide confidence intervals, industrial power availability or the combined duration of grid and backup service.

## Separate 2021 comparison

The [Iraq Labour Force Survey 2021][ilo], produced by Iraq’s CSO, KRSO and the ILO and published 5 July 2022, supplies all columns carrying `_2021`. These residential household survey estimates use the 19th ICLS labour definitions. Survey design, timing and classifications differ between rounds. Do not join the two surveys into a growth series without harmonisation.

| Series | Source in the [ILO report][lfs] |
|---|---|
| Participation and unemployment, aged 15+ | Table 4, p. 15, 19th ICLS columns. Employment ratio uses the same formula as above. |
| Youth outside employment, education and training | Annex C, T12, p. 102. `neet_2021` uses the whole population aged 15–24. |
| Participation by sex | T28, p. 114. Subtract inactivity from one for each sex aged 15+. |
| Population aged 15+, employed, unemployed | T30, p. 116. Counts are weighted persons, rounded to integers. |
| Public and private employment | T42, p. 125. `*_jobs_2021` counts people by main job. Shares divide by employed people. The sector classification differs from IHSES3. |

The LFS advises caution with estimates between 20,000 and 120,000 people. We omitted suppressed categories. Its governorate tables provide working-hour bands, so no 2021 local hours mean was inferred.

## Verification

The tables were extracted from the original PDFs and checked against page images or text, using the governorate blocks only. Both PDFs were retrieved on 13 December 2026. For IHSES3 add 24 to the printed page number to locate the PDF page, and for the LFS add two. File SHA-256 digests identify the editions used.

| Report | SHA-256 |
|---|---|
| IHSES3 | `bb3cf5fd18a9569d022fc4adaa594f749dec887490005314573c59346e3fdfb7` |
| LFS | `10cb33518fe53d8c9e80782e9ab6324a6de17de2f0954e6bf1fd015f1e88b25a` |

From `national/`, run `python3 -B -m unittest atlas.test_labour` offline. Each LFS participation and unemployment rate agrees with the independently tabulated counts to the published precision. Area sums for population, workers, unemployed and sector counts differ from the corresponding national totals by at most two people. The checks cover conversion, coverage and arithmetic. They cannot establish survey accuracy or future conditions.

[ihses]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=261
[design]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=26
[sample]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=48
[water]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=118
[grid]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=130
[q434]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=587
[activity]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=268
[hours]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=271
[sector]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=272
[income]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=285
[spend]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=320
[summary]: https://hci.mop.gov.iq/wp-content/uploads/2026/09/%D8%A7%D9%84%D8%AA%D9%88%D8%B2%D9%8A%D8%B9-%D8%A7%D9%84%D8%B3%D9%83%D8%A7%D9%86%D9%8A-%D9%81%D9%8A-%D8%A7%D9%84%D8%B9%D8%B1%D8%A7%D9%82.pdf#page=45
[ilo]: https://www.ilo.org/publications/iraq-labour-force-survey-2021
[lfs]: https://www.ilo.org/sites/default/files/wcmsp5/groups/public/%40arabstates/%40ro-beirut/documents/publication/wcms_850359.pdf
