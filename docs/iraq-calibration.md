# What would have to be true for Basket first to work?

**The national accounts balance under the chosen assumptions. Iraq’s ability to deliver at this scale remains unverified.** The scenario takes non-crude receipts from $12.9bn to $2.62tn. It funds the basic order for 288 months, but public care supplies only 17.2% of estimated need in 2050. None of the proposed buyer groups provides independent evidence of paid orders.

[National guide](../national/README.md) · [Field checks and decision rights](../national/FIELDWORK.md) · [Published data](data/README.md)

## What is observed at the start?

The first column combines observations and estimates dated 2024. The second uses the model’s synthetic 2026 opening. The third is the first simulated year. The differences span time and in some cases definitions. A dash means there is no comparable account. Money is in constant 2024 prices. [Download the units and sources](data/iraq-baseline.csv).

| Measure | Iraq 2024 | Opening 2026 | Model 2027 | Basis |
| --- | ---: | ---: | ---: | --- |
| Residents · million | 46.12 | 47.82 | 48.67 | [Census](https://en.964media.com/storage/2025/11/lPXSYHZyvkuz2kR3ZiOPEmZQBT2sT2wj2oTp1.pdf) · Synthetic start |
| Household purchases per person · USD/year | 2,294.77 | 2,714.21 | 3,224.62 | [Survey](https://mop.gov.iq/archives/29726) · Survey annualised |
| GDP · USD bn | 274.60 | 274.60 | 283.74 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · Opening anchor |
| Private consumption · USD bn | 168.60 | 129.78 | 156.95 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · Implied share vs household use |
| Public consumption · USD bn | 64.26 | 56.83 | 61.51 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · Implied share vs public use |
| Domestic investment · USD bn | 38.17 | 38.17 | 103.34 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · Share applied to GDP |
| Non-oil GDP · IQD tn | 217.70 | — | — | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · No like-for-like output split |
| Oil produced · million bbl/day | 3.86 | — | — | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · No volume series |
| Oil exported · million bbl/day | 3.37 | — | — | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · No volume series |
| Crude exports · USD bn | 98.40 | 98.40 | 98.40 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=34) · Opening anchor |
| Other goods and services exported · USD bn | 12.90 | 12.90 | 12.90 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=34) · Opening anchor |
| Imports · USD bn | 107.90 | 107.90 | 149.36 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=34) · Opening anchor |
| Central oil revenue · IQD tn | 128.70 | — | 111.80 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=31) · Treasury starts in 2027 |
| Foreign reserves · USD bn | 100.30 | 40.00 | 53.68 | [IMF](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30) · Gross vs usable FX |

The [Ministry of Planning household survey](https://mop.gov.iq/archives/29726) reports 248,600 IQD per person per month. Multiplying by 12 and dividing by 1,300 gives the survey comparison above. The macro estimate uses private consumption of 84.8% less 23.4% of GDP, from [IMF report 25/183, table 1](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=30). Coverage, imputed services and the population denominator need harmonising before using either as a household target.

Household and public use total **$186.615bn**. The model separately adds **$35.892bn** of inventory change and a **$10.524bn** opening reconciliation. Investment is $38.169bn and net trade is $3.400bn. Together they reproduce GDP of $274.6bn. The [opening ratios](../national/iraq/life/accounts.py) need an independently dated expenditure breakdown. Neither extra entry continues after opening. The first growth rate therefore spans a change in accounting composition.

Gross reserves are a stock. The model starts with $40bn available for transactions. It provides no asset-by-asset explanation for the $60.3bn difference. Gross crude exports are receipts at the border. Treasury oil revenue is a separate fiscal flow after operating costs and the fiscal share. Do not add both. In each model year, closing FX equals opening FX plus crude and other export receipts, less all imports and remittances, plus net financing and outward investment income. Imported components and selling costs already enter imports. The [annual bridge](data/iraq-demography.csv) checks this identity alongside the GDP expenditure identity.

## Why can population rise while births fall?

The [census age groups](https://en.964media.com/storage/2025/11/lPXSYHZyvkuz2kR3ZiOPEmZQBT2sT2wj2oTp1.pdf#page=6) scale proportionally to 47.82m in 2026. The model reuses the [2024 health statistics, pp. 33–34](https://cosit.gov.iq/documents/environment/stat/Full%20Report/%D8%AA%D9%82%D8%B1%D9%8A%D8%B1%20%D8%A7%D9%84%D9%85%D8%A4%D8%B4%D8%B1%D8%A7%D8%AA%20%D8%A7%D9%84%D8%B5%D8%AD%D9%8A%D8%A9%202024.pdf#page=33) as opening proxies, with 1,018,946 births inside Iraq and 149,066 deaths. It excludes births abroad. These are event counts. There is no age-specific fertility schedule, life table or observed migration series.

In Basket first, annual births decline 1%, deaths grow 2.5% and migration is zero. Births still exceed deaths by about 532,000 in 2050. Each year one fifteenth of children and one fiftieth of working-age residents advance a band. Deaths are allocated by opening group size weighted by 0.001, 0.002 and 0.055. Net migration enters the middle band. Household size moves from the census ratio to four.

The decline stress compounds births at −6% and deaths at +5% with 300,000 net departures each year. It deliberately combines extremes of the existing controls. Both cases rerun purchases, staffing, construction, care and trade. [All 48 years and annual balances](data/iraq-demography.csv) use people for age bands and flows, millions for residents and households, equivalent hours per adult for care, million cubic metres for water and GWh for electricity.

| Case · year | Births m | Deaths m | Net migration m | 0–14 m | 15–64 m | 65+ m | People m | Households m | Purchases USD/person | Care met % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Basket first · 2027 | 1.009 | 0.153 | 0.000 | 17.013 | 29.416 | 2.243 | 48.67 | 8.61 | 3,225 | 15.7 |
| Basket first · 2035 | 0.931 | 0.186 | 0.000 | 15.849 | 32.953 | 6.217 | 55.02 | 10.83 | 5,449 | 16.8 |
| Basket first · 2050 | 0.801 | 0.270 | 0.000 | 13.788 | 36.914 | 13.791 | 64.49 | 16.12 | 80,135 | 17.2 |
| Decline stress · 2027 | 0.958 | 0.157 | -0.300 | 16.962 | 29.115 | 2.241 | 48.32 | 8.55 | 3,231 | 15.7 |
| Decline stress · 2035 | 0.584 | 0.231 | -0.300 | 14.255 | 30.114 | 5.838 | 50.21 | 9.89 | 5,868 | 16.9 |
| Decline stress · 2050 | 0.231 | 0.481 | -0.300 | 8.289 | 27.597 | 10.112 | 46.00 | 11.50 | 115,755 | 17.4 |

A smaller denominator alone can increase purchases per person. The unusually high age 65+ share also needs testing against single-year cohorts before estimating long-term staffing or care.

## Who buys the output?

Non-crude receipts rise **202.9 times** in 23 years, equivalent to **26.0%** annual compound growth. The largest ten lines account for **66.4%** of the final total. Only **22 of 60** have a catalogue unit price. Lines without one contribute **$821.84bn**. The model attributes **$2,168.46bn** to repeat catalogue business.

| Largest 2050 lines · USD bn | Base pool | Capacity | Orders | Collected | Of which repeat | Foreign inputs | Selling costs | Implied paid volume |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| AI & software products | 1,500.00 | 463.29 | 463.37 | 462.84 | 414.63 | 18.88 | 33.65 | 46.28m annual licences |
| Engineering & architecture | 750.00 | 192.95 | 193.01 | 192.77 | 168.89 | 6.88 | 14.16 | 0.39m design contracts |
| Books, publishing & information | 700.00 | 153.35 | 153.57 | 153.20 | 134.23 | 6.25 | 9.86 | 1,532.03m paid subscriptions |
| International construction contracting | 660.00 | 152.19 | 152.24 | 152.05 | 130.10 | 8.27 | 11.29 | Unpriced |
| Modular buildings & interiors | 900.00 | 151.11 | 151.35 | 144.35 | 114.16 | 7.61 | 11.31 | 1.44m building kits |
| Consumer brands & appliances | 1,250.00 | 140.24 | 140.40 | 133.97 | 100.73 | 8.88 | 10.70 | 535.89m consumer products |
| Professional & business services | 750.00 | 133.86 | 133.98 | 133.73 | 117.05 | 5.46 | 9.83 | 2.67m service retainers |
| Finance & insurance services | 900.00 | 128.84 | 128.96 | 128.72 | 110.83 | 4.81 | 9.53 | 128.72m annual fee accounts |
| Licensing & industrial IP | 500.00 | 121.34 | 121.36 | 121.22 | 105.90 | 4.12 | 8.92 | 0.12m licence agreements |
| Higher education & learning | 550.00 | 115.38 | 115.49 | 115.27 | 100.25 | 3.92 | 8.50 | 11.53m annual enrolment equivalents |

[All 1,440 product years](data/iraq-scale.csv) include a proposed buyer test, investment, commissioning, quoted relative cost, reachable business, bids and wins, capacity, staffing, losses, inputs and collections. The base pool is the original 2050 spending assumption before access, competition, growth and technology adjustments. A bid is a value, not a distinct buyer. Payments after collection losses split into new and repeat sales. Add legacy receipts and programme exports once to reach the national total.

A price converts a value into **equivalent units**. For example, the publishing line implies 1.53 billion subscriptions. A catalogue quote cannot establish that many distinct subscribers, or capacity to serve them. For travel use itinerary trips separately. The Iraqi input column measures replacement invoices and can contain imported parts. It cannot establish a complete local content share. Net FX subtracts foreign inputs and selling costs before capital, owner claims and taxes.

No catalogue line yet has independent, matched evidence for the full chain of plant throughput, material bills, supplier qualifications, skilled shifts, electricity, water, certification, buyer commitments and collections. The [eleven-country experiment](iraq-outreach.md) is separate. The fixed offer produces $45.50m of retained producer margin before project costs against $146.68m of foreign work alone. Require a paid trial and an independently reviewed repeat order before expanding a commercial budget.

## How much depends on buyers?

The percentages vary only the size of the assumed buyer pools. The last two runs also turn off the four public project allocations. The empty book requires dated customer evidence for all new catalogue sales and investments, keeps the legacy path, and supplies no records. This is a downside test. Actual buyers may exist outside the supplied material.

| 2050 case | Exports $bn | Investment $bn | Public projects $bn | FX stock $bn | Basic $/person | Optional $/person | Wallet $/person | Total $/person | Care % | Short months |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Empty book | — | — | — | — | — | — | — | — | — | — |
| 10% pool | 550 | 3,445 | 32 | 390 | 2,004 | 34,005 | 46,196 | 82,205 | 17.2 | 0 |
| 25% pool | 1,307 | 3,734 | 1,151 | 2,661 | 1,973 | 26,429 | 40,490 | 68,892 | 17.2 | 0 |
| 50% pool | 1,748 | 4,325 | 1,268 | 4,801 | 1,971 | 27,585 | 43,988 | 73,544 | 17.2 | 0 |
| 75% pool | 2,171 | 4,859 | 1,367 | 6,373 | 1,970 | 28,422 | 46,778 | 77,169 | 17.2 | 0 |
| 100% pool | 2,618 | 5,368 | 1,453 | 7,717 | 1,970 | 29,112 | 49,052 | 80,135 | 17.2 | 0 |
| 10% pool without projects | 557 | 3,493 | 0 | 359 | 1,988 | 34,620 | 46,940 | 83,548 | 17.1 | 0 |
| 100% pool without projects | 1,713 | 4,283 | 0 | 8,188 | 1,962 | 29,450 | 43,187 | 74,599 | 17.1 | 0 |

**Empty book** · 2050-01 needs an additional USD 642.945m to cover protected production inputs. The check reserves the rest of the year’s protected inputs. A failure leaves the remaining outcomes blank. This is the uncovered amount at that decision, without any conclusion about how much bridge funding would be sustainable.

**Why can purchases rise as exports fall?** At 10% of the assumed pool, optional purchases rise about $4,893 per person, more than the $2,856 drop in wallet spending. These orders use the remaining domestic capacity after ordinary orders and investment. The smaller market also leaves much less investment and FX. Care stays near 17%. A policy ranked on purchases alone could reward a loss of productive capacity.

Public use includes [science, technology, culture and environmental contracts](../national/iraq/life/prosperity.py). The reference spends $1,453bn on those projects in 2050, including $350bn abroad. At 10% it spends $32bn, with no foreign project work across the entire path. The model checks FX cover and scales work with paid experience. Other public use stays near $67bn. Turning these projects off in both cases leaves the household ranking reversed relative to exports. The experiment measures budget interactions and cannot establish the value of the research or any causal return from cultural exchange. [Full results including the public spending split](data/iraq-buyer-pools.csv).

## Can a family decline paid work?

The monthly checks cover financial claims and two illustrative orders. The reference still has a housing gap in 12 years and some unserved electricity and water demand in all 24. Those national shortages cannot identify the households affected. [Four household groups](data/iraq-group-months.csv) and [18 census areas](data/iraq-regional-provision.csv) are separate margins. Their intersection is unknown. The [local evidence check](../national/FIELDWORK.md) tests nine essentials for the same household in the same month, including combined affordability and the right to decline. There are no field observations in this release.

Rebuild with `python3 -B scripts/calibration.py` from the repository root. Add `--check` to compare every published row with a fresh run. Edit [the source note](../scripts/calibration.md.in) and [calculation](../scripts/calibration.py) together when changing assumptions.
