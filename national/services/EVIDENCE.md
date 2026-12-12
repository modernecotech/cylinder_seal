# Can the budget keep services running?

**A capital payment this year may settle work completed last year.** To judge what residents receive, check when bills fall due, how much new work is delivered and how many people share the service.

## What the federal accounts show

The Central Bank of Iraq reports federal budget execution in nominal IQD millions. The table converts December cumulative amounts to **trillion IQD**, rounded to three decimals. Investment is part of spending.

| Bulletin | Revenue | Spending | Investment | Deficit |
| --- | ---: | ---: | ---: | ---: |
| [2024, table 31](https://cbi.iq/static/uploads/up/file-178902674077067.pdf#page=67) and [table 35](https://cbi.iq/static/uploads/up/file-178902674077067.pdf#page=74) | 140.774 | 150.527 | 25.313 | 9.753 |
| [2025, table 31](https://cbi.iq/static/uploads/up/file-178928577587683.pdf#page=67) and [table 35](https://cbi.iq/static/uploads/up/file-178928577587683.pdf#page=74) | 124.185 | 141.228 | 22.064 | 17.043 |

Revenue fell faster than spending. The [World Bank's April 2026 Iraq assessment, p. 16](https://documents1.worldbank.org/curated/en/099635304152611739/pdf/IDU-5b2c845c-675f-43d2-8411-9d2c38f7624b.pdf#page=16) reports payment delays and accumulating arrears in 2025 even as investment fell short of plans.

The [monthly replay](../fiscal.py) subtracts successive [cumulative totals](../inputs/cbi_budget.csv) within each year and tracks domestic debt as a stock. The federal figures include a Kurdistan Regional Government line but lack a consolidated regional account. The [model's opening figures](../inputs/anchors.json) retain a separate IMF central government estimate. Differences in coverage, timing or financing cannot establish how much suppliers are owed.

## Which payments can wait?

An order commits future funds. Once work is verified, the amount payable and due date matter. An unpaid bill becomes an arrear when its due date passes. [IMF expenditure control guide, pp. 8–9](https://www.imf.org/external/pubs/ft/tnm/2016/tnm1602a.pdf#page=8)

- **Reported pressure.** [IMF staff estimated](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=10) nearly IQD 14 trillion in domestic arrears in 2024, including fuel, electricity and capital spending. [First-quarter 2025 capital disbursements](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf#page=13) went towards 2024 arrears. The report records no new capital project approvals that quarter. Iraq's [Planning Ministry](https://mop.gov.iq/archives/36522) reviewed stalled projects and contractor compensation in February 2026.
- **Policy trade-off.** The [IMF's 2025 consultation](https://www.imf.org/en/News/Articles/2025/07/08/pr-25243-iraq-imf-executive-board-concludes-2025-article-iv-consultation) recommends protecting critical investment in transport and electricity. Postponing a proposed upgrade can release near-term funds at the cost of future capacity. Delaying payment for accepted work leaves a liability outstanding.

## What a fixed budget buys per resident

Iraq's [final 2024 census](https://mop.gov.iq/archives/35531) counted 46,118,793 residents. The [November 2026 medium projection from the Planning Ministry and UNFPA](https://iraq.unfpa.org/en/news/ministry-planning-and-unfpa-launch-node4-depth-studies-iraqs-2entity24-census-drive-evidence) reaches about 73.77 million in 2050. With unchanged real spending and unit costs, that would leave **37.5% less purchasing power per resident** than in 2024. Actual service depends on local needs, staffing, infrastructure and productivity.

The 37.5% comparison spans 2024–2050. The [simulation](../METHODS.md#opening-and-continuity-accounts) starts each rule from the same 2027 spending target per resident in constant model dollars. One path uses the model's demographic assumptions. The other changes only the birth assumption to reach 73.77 million residents in 2050. Matching that endpoint leaves the intervening years and age structure uncertain.

The [six funding rules](design.json) compare a fixed real budget with five alternatives. They vary how much uncommitted work can be cancelled, whether the funds support services or reduce financing needs, and how many jobs additional service spending supports. These are hypothetical choices. Testing the results requires dated contracts, verified invoices, payment records and local service data.
