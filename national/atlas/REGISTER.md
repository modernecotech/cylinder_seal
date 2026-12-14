# What the Iraq atlas knows about a place

[Open the atlas](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/atlas/index.html) · [Download the inventory](inventory.csv) · [Household survey guide](LABOUR.md) · [Production guide](PRODUCTION.md)

**Start by filtering `kind` to `area`.** Each of the 18 census areas has 106 fields. Read the year, unit and status before comparing values. A blank value with status `unknown` means the register has no figure for that place and period. For example, Basra has **zero** reported barley production in 2023 and **no reported figure** in 2024. [The crop tables explain the difference](PRODUCTION.md#winter-crops).

## What the rows represent

[Inventory version 1](inventory.csv) has 1,950 rows. These cover selected resources and indicators of need. Counts of individual homes, workshops, schools or assets needing repair would require local inventories.

| `kind` | Rows | How to use them |
|---|---:|---|
| `area` | 1,908 | Join `location` to `area` in the [census groups](../inputs/governorates.csv) or `id` in [places](places.csv). Within a location, select one `field` and check its `year`. |
| `climate_input` | 19 | Original governorate scores, with the corresponding census group in `reference`. The area rows already include the joined score. |
| `facility_reference` | 23 | One entry per listed facility or shared group. Match `reference` to `id` in the [facility list](production_facilities.csv) to find the operator and plant name. Locally assignable capacity already appears in area rows. |

The `domain` groups related fields. `source` identifies the study or table, `source_doc` locates its guide relative to this folder and `uncertainty` gives a qualification. A vertical bar separates multiple references or locations. The four statuses count records across all three kinds.

| Status | Rows | Meaning |
|---|---:|---|
| Observed | 69 | Census counts, survey sample counts and administrative electricity sales |
| Estimated | 1,701 | Survey estimates and conversions, selected facility capacities, climate indices and solar climatologies |
| Assumed | 90 | Five planning choices per area covering the institutional grouping, heat zone, visitor index, road distance and rail share |
| Unknown | 90 | Missing values for agriculture (41), industry (21), materials (25) and electricity sales (3) |

A location associates a record with a place. Ownership, entitlement to use an asset, available capacity, payment obligations and procurement eligibility require separate evidence. [Opportunity owners](opportunities.csv) are proposed delivery arrangements. The [USGS facility table](https://pubs.usgs.gov/myb/vol3/2024/myb3-2024-iraq.pdf#page=5) groups some plants under common capacities. C2’s six plants contribute once to Nineveh. C1 and C3 span areas and remain unallocated. P09 has a reported capacity but a blank location. The missing location does not count as a missing capacity value. See [facility coverage](PRODUCTION.md#selected-industrial-facilities).

## Joining places without filling gaps

The [national sources](../inputs/sources.json) give the 2024 census basis for 46,118,793 residents. Its 18 groups include Halabja within Sulaymaniyah. [UNDP’s 2025 assessment](https://www.undp.org/iraq/publications/climate-vulnerability-index-iraq) covers 19 governorates. The [climate rows](../inputs/climate.csv) preserve both scores. For the combined area the model selects the higher score, Halabja’s 0.1682238, as a conservative assumption. It is a vulnerability index, with no interpretation as a probability of loss.

Duhok, Erbil and Sulaymaniyah have [household and labour survey estimates](LABOUR.md). The [federal crop and industrial reports](PRODUCTION.md) and the electricity sales tables below leave gaps there. Erbil still has listed steel capacity. Keep the source fields separate and join onto all 18 areas, retaining unmatched values. Restrict totals to reporting areas and state the coverage. Rates require their own denominators, especially participation among people aged 15+ and unemployment among labour force participants.

In [project preparation](project.py), the default [scenario](assumptions.json) can proceed with explicit proxies for those gaps. Missing wheat production uses 0.25 tonnes per rural resident, half treated as irrigated. Missing large establishments use 18 per million residents. Missing sales use 1.6 MWh per resident to weight the allocation of programme electricity. These choices affect the simulation. The inventory keeps the gaps visible.

## Electricity and sunlight

The [Iraqi statistics authority’s water and electricity catalogue](https://ihsa.gov.iq/ar/DynamicPage/Menu/70) lists the electricity reports. Select **التقارير**, **احصاء مشاريع الكهرباء لسنة 2024**, then **نعم**. The official 33-page report **مؤشرات الطاقة الكهربائية لسنة 2024** is from the Industrial Statistics Directorate (2025). The Ministry of Electricity supplied the data. Table 4 on printed p. 15 (PDF p. 19) gives 23 distribution rows. All 15 group totals reconcile independently with Table 6, printed p. 17 (PDF p. 21). Table 7 distributes Baghdad sales differently within the city. This register follows Table 4. The downloaded report has SHA-256 `6c7a4a9998938e28caad855bd4ea2580bdb8ce7ad0aad5d02b33577e0ae47f1a`.

[Sales by distribution zone](energy.csv) total **67,468,788 MWh across 23 zones in 15 governorates**. Dhi Qar includes North of Nasiriyah for 4,035,936 MWh. Basra includes North of Basra for 9,646,209 MWh. Count each zone once. Sales do not measure unmet demand or outage duration. The separate [household grid hours](LABOUR.md#household-services-in-202324) estimate uses bands of daily supply over the previous week.

[Solar data](solar.csv) use the [NASA POWER climatology API](https://power.larc.nasa.gov/docs/services/api/temporal/climatology/) with the renewable energy community (`RE`) and parameter `ALLSKY_SFC_SW_DWN`. Each [representative point](places.csv) has 12 monthly values and an annual mean for January 2001 through December 2025, in kWh/m²/day. The annual field is `sunlight`. The [Baghdad request][power] returned 5.369 for the annual mean. Nearby points can share a grid value. Estimating panel output additionally requires a conversion assumption such as the default `solar_ratio` of 0.75.

## Wetlands and culture

[Site references](sites.json) accompany the inventory. Join an area by membership in each entry’s `areas` list. Count shared sites once by identifier or name. A missing entry indicates a gap in this selection.

- The [Ramsar Iraq list](https://rsis.ramsar.org/sites/default/files/rsiswp_search/exports/Ramsar-Sites-annotated-summary-Iraq.pdf) gives 537,900 designated hectares across the Central Marshes, Hammar Marsh, Hawizeh Marsh and Sawa Lake. The atlas associates Al-Nasyriah with Dhi Qar and Amara with Maysan. The designated extent provides no reading of current inundation or land available for development.
- The [UNESCO Iraq list](https://whc.unesco.org/en/statesparties/iq) supplies six World Heritage properties and inscription years. The Ahwar spans multiple locations. The [Al-Mudhif craft tradition](https://ich.unesco.org/en/RL/traditional-craftsmanship-of-the-mudhif-building-01950) received [intangible heritage recognition in 2023](https://ich.unesco.org/en/decisions/18.COM/8.B.35). [Baghdad joined UNESCO’s Creative Cities Network for literature in 2015](https://www.unesco.org/en/creative-cities/baghdad).
- The simulation uses site presence to vary potential project scale. The [habitat and cultural calculations](services.py) use assumed areas and condition changes. They cannot establish conservation status, visitor demand or community consent.

## Maintaining the register

1. Update the underlying tables and their guides. Record the survey period, geography, units, exclusions and source. For solar updates inspect the returned period, coordinates and missing-value marker. NASA’s default climatology can advance.
2. Check the geographic joins, the accounting of shared assets and the source totals. Update [evidence.py](evidence.py) and [the inventory tests](test_inventory.py) when definitions change. The version identifies the format. The repository revision identifies the snapshot.
3. Run these commands from `national/`. The first regenerates the CSV from local files. The second checks it without writing.

```sh
python3 -B -m atlas.evidence
python3 -B -m atlas.evidence --check
python3 -B -m unittest atlas.test_inventory atlas.test_labour atlas.test_production
```

If a model input changed, rebuild the public results with `python3 -B -m atlas.public` and the page with `python3 -B -m atlas.explore` in a NumPy environment. Review differences in coverage and outcomes before publishing. The offline checks verify calculations against the checked-in inputs. New source releases still need independent review.

[power]: https://power.larc.nasa.gov/api/temporal/climatology/point?parameters=ALLSKY_SFC_SW_DWN&community=RE&longitude=44.36&latitude=33.31&format=JSON
