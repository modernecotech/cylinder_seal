# Food and industry across Iraq

In 2024 Nineveh reported **1,393,738 tonnes of wheat**, including 955,698 tonnes from rainfed land. In Salah al-Din, irrigated land accounted for 844,813 of 854,272 tonnes. These are useful starting points for comparing drought and pumping risks. Translating a loss of rainfall or electricity into a loss of grain still requires a response assumption.

[Survey rows](production.csv) · [Plant groups](production_facilities.csv) · [Reader and checks](../engine/geography/production.py) · [Tests](test_production.py)

## How to use a row

Run the following from `national` with Python 3.11 or later.

```sh
python3 -B -c 'from atlas.production import load; print(load()["Nineveh"])'
python3 -B -m unittest -q atlas.test_production
```

`load()` returns one record for each of the 18 [study areas](../inputs/governorates.csv). Years default to **2024**. The suffix `_2023_` marks an earlier harvest. Empty cells become `None`. Report coverage before aggregating. A model which fills any gaps should keep those assumptions in a separate column.

| Returned fields | Unit and interpretation | Classification |
|---|---|---|
| `wheat_t`, `barley_t`, `wheat_2023_t`, `barley_2023_t` | Tonnes of grain produced during the winter season | Official estimates |
| Corresponding `_ha` fields | Hectares cultivated. The source uses Iraqi donums of 2,500 m², divided by four here | Converted estimates |
| `wheat_harvested_ha` | Hectares harvested, excluding damaged area | Converted estimate |
| `wheat_irrigated_t`, `wheat_rainfed_t` and corresponding `_ha` fields | Components of the wheat totals, by irrigation method | Official estimates and reconciled zeros |
| `large_establishments`, `large_paid_workers`, `large_unpaid_workers` | Operating large industrial establishments and headcounts in the federal survey | Reported counts |
| `large_payroll_iqd_m`, `large_output_iqd_m`, `large_inputs_iqd_m`, `large_sales_iqd_m` | Annual remuneration including benefits, gross production, production inputs and sales. Each figure in millions of current IQD equals the published thousands of IQD divided by 1,000 | Converted survey values |
| `cement_capacity_t`, `steel_capacity_t` | Listed Portland cement and steel product capacity in metric tonnes assignable to one area | Reported facility capacities, partial coverage |

## Winter crops

The Agricultural Statistics Directorate of Iraq’s statistics authority publishes the reports under [المحاصيل المؤقتة](https://ihsa.gov.iq/ar/DynamicPage/Menu/62). Select **تقارير الحنطة والشعير**, then the season. The portal opens a temporary PDF address. Page numbers below are the printed numbers inside each report.

- **2024** — `تقرير الحنطة والشعير 2024`, methodology and coverage on p. 1, wheat Tables 2–5 on pp. 7–9, barley Table 8 on p. 15. The directorate estimated yields, damage and green forage shares with provincial agriculture offices while census work was underway. The irrigation breakdown concerns the private agricultural sector.
- **2023** — `تقرير الحنطة والشعير لسنة2023`, methodology and coverage on p. 1, wheat Table 4 on p. 8 and barley Table 10 on p. 15. The report describes multistage sampling and field measurement. Differences between years can reflect changes in method and coverage as well as changes on farms.

Both reports exclude the Kurdistan Region and some villages in Nineveh, Kirkuk, Diyala, Anbar and Salah al-Din. The 2024 wheat rows cover 15 governorates with those exclusions. They sum to 5,234,171 tonnes on 8,177,177 cultivated donums. Of this harvest, 4,194,688 tonnes came from irrigated land and 1,039,483 from rainfed land. The five areas with rainfed production appear in Table 4. For each other reporting area Table 3 equals Table 5 in both output and cultivated area, giving a zero rainfed residual. Duhok, Erbil and Sulaymaniyah remain unknown.

In 2024 the barley table omits Basra. Its 2023 row explicitly reports 620 donums and zero tonnes. Keep these two cases distinct. The 14 reported barley rows in 2024 sum to 164,495 tonnes. The retained rows also agree with the governorate cells in the annual agricultural abstract, Tables 3/1 A and B. The checks use the detailed seasonal reports for totals.

These totals describe a specific reporting area. They cannot stand in for national food supply, available surplus, market deliveries or the water required per tonne. Recorded planting includes damaged land and may include barley grown for green forage.

## Large industry

Open the [Industrial Statistics Directorate catalogue](https://ihsa.gov.iq/ar/DynamicPage/Menu/69) and select **المنشآت الصناعية الكبيرة** and the **تراكمي 2024** report, published in 2025. The scope on pp. 1–2 covers operating large establishments in manufacturing and non-oil mining and quarrying outside the Kurdistan Region. The frame derives from the 2009 establishment census with annual updates. Small, informal and medium-sized activity require separate evidence.

Printed Tables 13–15 on pp. 50–52 give employment and remuneration, production and sales, and inputs. The 941 covered establishments reported 151,351 paid workers and a further 676 unpaid workers. These headcounts include permanent and temporary paid staff. Neither vacancies nor spare industrial capacity can be inferred from them. Gross production less inputs gives a survey value-added measure. Adding sales or payroll again would count the same activity more than once.

## Selected industrial facilities

The [USGS 2024 Iraq Minerals Yearbook, facilities table, pp. 5–6](https://pubs.usgs.gov/myb/vol3/2024/myb3-2024-iraq.pdf#page=5), published in August 2026, identifies major facilities. The register follows the source’s Portland cement and steel products categories. White cement and raw steel have different product definitions. Operator names are abbreviated. Local identifiers starting with P and S follow the order of the individual entries. The C codes come from the report.

- C1 shares 5,000,000 tonnes across Anbar and Kirkuk. C3 shares 7,000,000 across four southern governorates. Both stay in the register without an allocation to any single governorate.
- C2’s six plants all lie in Nineveh. The loader counts their common 5,630,000 tonnes once.
- P09’s location is unavailable in the table. Its 6,000,000 tonnes remain unassigned even though the plant has a name.

The mapped totals are 24,570,000 tonnes of Portland cement capacity and 5,485,000 tonnes of steel products capacity. These include listed facilities in Erbil and Sulaymaniyah, where the federal survey leaves a gap. A missing facility entry leaves capacity unknown. A reported capacity gives no assurance of actual production, utilisation, available power, maintenance condition or qualified supply for a new project. Avoid adding plant figures to survey output or treating the register as a complete census.

## Checking the editions

On 13 December 2026 the following PDF files were obtained from the linked publishers. The SHA-256 values identify the editions used for verification. The links open the current catalogues because the former COSIT document paths redirected during the website migration. A publisher can replace a PDF without changing its title.

| Document | PDF pages for the geographic tables | SHA-256 |
|---|---|---|
| 2023 wheat and barley | 13, 20 | `b0d77b88e204a2873340f549bfd550e857971e52e2fc050f66f638b1d776f64d` |
| 2024 wheat and barley | 13–14, 20 | `4e1b8fd35b8d8a182bbcc17ce33c40f53828019e4ed481253cd9aee8468f8146` |
| 2024 cumulative large industry | 54–56 | `6b4d2669664f8b44e198dc0f4556cc9b52b3f372b32d5b30af4a4585e1a726b4` |
| 2024 USGS Iraq | 5–6 | `4199497e8d1278298a2bd6f6fc9f44b7e780a36bc8c3c29ab375afed6c0087f5` |

Reconcile subtotal differences and boundary changes before replacing any series. The offline checks cannot establish survey accuracy or infer missing areas.
