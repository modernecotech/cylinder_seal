# What does the household spending gap measure?

**The survey values what households receive and use. A household can receive a service without paying cash for it that month.** The difference between two national averages cannot tell us how much families borrowed, how many went without essentials or what a government would have to pay.

## Two published comparisons

All amounts below are **Iraqi dinars per person per month**. The last column is spending minus income. The first two rows are survey estimates from the same survey round. The last two are model assumptions.

| Basis | Income | Spending | Difference |
| --- | ---: | ---: | ---: |
| Ministry release used in the [original national inputs](../inputs/anchors.json) | 201,300 | 248,600 | 47,300 |
| Detailed survey tables, spending at market prices | 201,400 | 284,600 | 83,200 |
| Remove imputed rent from spending alone | 201,400 | 250,700 | 49,300 |
| Remove equal amounts from both sides, main regional case | 167,500 | 250,700 | 83,200 |

The [Ministry of Planning release of 26 February 2025](https://mop.gov.iq/archives/29726) gives the first pair. The [ministry's population study, PDF p. 48](https://hci.mop.gov.iq/wp-content/uploads/2026/09/%D8%A7%D9%84%D8%AA%D9%88%D8%B2%D9%8A%D8%B9-%D8%A7%D9%84%D8%B3%D9%83%D8%A7%D9%86%D9%8A-%D9%81%D9%8A-%D8%A7%D9%84%D8%B9%D8%B1%D8%A7%D9%82.pdf#page=48) labels the spending figure **real expenditure** and the income figure **total income**.

The [2026 Iraq Household Socio-Economic Survey tables (IHSES-III)](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=1) report monthly income by governorate and urban or rural residence in [Table 8-1, p. 285](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=285) and **market-price** spending by commodity group in [Table 10-1, p. 320](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=320). We use the per-person columns and multiply thousands of dinars by 1,000. The publications do not supply a complete reconciliation between the two pairs. Only the market-price series is used in the rent adjustments. The larger difference does not measure a change over time.

## Why rent matters on both sides

[Table 10, p. 309](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=309) gives national averages of 33,900 for imputed rent (code 4211) and 4,000 for rent actually paid (4111). The latter averages across the population, including people who pay no rent. Both scenarios retain paid rent. Subtracting 33,900 from 284,600 leaves a **spending proxy** of 250,700.

The [field manual, pp. 631–632](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=631) counts housing services even when no rent changes hands. The [property income instructions, p. 656, item 5](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=656) also include estimated rent on owner-occupied homes. Removing an equal amount from income gives 201,400 − 33,900 = 167,500. That leaves the difference unchanged. **The matching amount and coverage are unknown.** Neither adjustment establishes actual cash purchases or a statistical bound on them.

Other differences can persist. The survey records purchases on credit or instalments in full on receipt, values some gifts and home production, and asks about [pay in kind](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=621) and [transfers and assistance](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=654). Timing, savings withdrawals, borrowing and incomplete reporting of informal earnings or remittances could all matter. The averages cannot identify their contributions. Treating all transfers as additional income risks counting them twice.

## How much public spending fits the assumed receipts?

At the census population, the matched income proxy totals 92.70 trillion IQD a year. Assigning all 78.6 trillion IQD of [model salaries and pensions](../inputs/anchors.json) to households leaves 14.10 trillion for transfers and private income combined. At most **51.27%** of the 27.5 trillion transfer line fits before the private income remainder turns negative. The [regional case](design.json) assumes 40%. Neither percentage measures what households actually receive.

## How the regional estimates are built

[Fieldwork ran from July 2023 to July 2024](https://documents1.worldbank.org/curated/en/099641504212589716/pdf/IDU-2666c9d6-2a72-4112-912d-deeb8c48bb48.pdf#page=2). The [survey design, pp. 26–27](https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=26) targeted 24,624 households across 171 districts, urban and rural, including the Kurdistan Region. This is the planned sample size. The national model uses 18 [census areas](../inputs/governorates.csv), grouping Halabja with Sulaymaniyah as documented in the [source register](../inputs/sources.json).

[The area data](ihses.csv) supply relative profiles. Weighting the published area figures by the 46,118,793 census residents gives approximately 194,973 for income and 277,632 for spending. Census counts differ from survey weights. For each column separately, divide each area value by its census-weighted average, then multiply by the selected national mean. This preserves each column's regional ratios. The resulting area values are simulated. The method cannot recover local cash spending, differences in tenure or variation within a governorate.

The detailed survey references use PDF page numbers. The SHA-256 digest of the edition used is `bb3cf5fd18a9569d022fc4adaa594f749dec887490005314573c59346e3fdfb7`.
