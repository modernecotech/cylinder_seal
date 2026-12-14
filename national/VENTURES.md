# What can one successful venture pay for next?

Imagine a group of families trying River Lines at a local court. An Iraqi team develops the rules and offers an optional season to overseas clubs. Renewing clubs become the first potential customers for an equipment workshop and a league app. Once both products have buyers, their makers can help another team test a new idea. Nobody has to play, sell, invent or invest to keep the same entitlement to income and services.

The [register](iraq/life/data/ventures.json) describes 14 proposals, their organisers, customers, retained capabilities, evidence to seek and possible successors. The reader resolves links against the current 75 material entries, 14 domestic activities and 60 overseas markets. Three proposals have [costed contracts](iraq/life/ventures.py). The others are ideas for investigation. Every commercial number is an assumption.

## Follow the money

Run these commands from the repository root. Choose a fresh directory for a detailed export.

```sh
python3 -B national
python3 -B national --audit
python3 -B national --economy --terms national/iraq/life/pilots.json --out national/output/my-pilots
```

Open `national/output/iraq/create.html`. **Explore ventures** follows the links between ideas. **Test income** preserves the supplied eight-year River Lines calculation. You can save its five controls as a one-team terms file. **National pilots** shows precomputed national runs for the population path with births falling 1% each year. Change the comparison or move the year slider. For all ten populations use **Economic conditions** in `index.html` or filter `ventures.csv` and `settlements.csv` by population and experiment.

| National case, 2027–2050 | Pilot exports collected | After foreign costs | Product development | Open studies |
| --- | ---: | ---: | ---: | ---: |
| Three pilots with reinvestment | $28,884,745 | $24,552,033 | $400,000 | $2,900,000 |
| No reinvestment | $21,990,024 | $18,691,520 | $0 | $0 |
| No renewals | $6,428,160 | $5,463,936 | $0 | $0 |
| No new buyers | $0 | $0 | $0 | $0 |

The comparison uses constant 2024 USD and rounds totals independently. Each pilot case spends $300,000 across three launches. With no buyers, the sponsors also lose $108,000 on outreach and overhead. Sales after foreign costs still have to cover domestic bills. Compare the whole national run with the no-pilot case before drawing conclusions about the country. Changes to taxes, household spending, investment and other exports also affect reserves.

**The income promise remains unmet.** Across the four cases, the 2050 average monthly payment is 100,000 IQD against about 273,136 IQD per resident after usable services. Creator earnings never enter the [test of independence](SETTLEMENT.md). A small commercial success cannot establish the viability of a universal income.

## Trace one season

1. In `activities.csv`, find the Confluence league in 2029. The model records about 687,605 visits. Household and public contributions already sit within domestic spending. The pilot uses prior visits as evidence of interest and never charges the wallets again.
2. In `programme_ventures.csv`, find `river` in 2030. Producers fund a $100,000 trial. The team approaches 180 clubs and wins an expected 28.8 orders at $3,000, collecting $86,400. Foreign costs take $12,960, outreach and overhead take $36,000 and local production costs about $18,941. That leaves $18,499 before export tax and the separate launch outlay.
3. In December’s `programme_transactions.csv`, follow the entries beginning with `river`. Approximately $6,475 goes to tax payable, $1,503 to creator payable and $4,509 back to producers. The team carries $6,012 for future development. January’s entries settle the combined tax and creator liabilities for all teams. December 2050 liabilities remain outstanding at the boundary.
4. The team pays for kit design in 2032 and the app in 2034. Separate sales start the following years. In 2036, River Lines finances an open performance study through the shared design work. The study spends resources and earns no assumed sales.
5. Match the year, month and team to the monthly ledger. Venture rows use dollars, `programme_monthly.csv` uses millions and `national.csv` uses billions. A payment carries both the USD equivalent and an IQD value at 1,300 IQD per dollar. The `currency` column identifies the settlement currency.

## Change the experiment

The [sample terms](iraq/life/pilots.json) give all controls. Omitting `ventures` leaves the original national comparison unchanged. An empty `ventures` object selects all three teams. The names below are the keys for `teams`.

| Team and lead buyer | First offer | First linked order | Second linked order |
| --- | --- | --- | --- |
| `palm` · retailer | Date range | Inspection cell design | Kitchen franchise |
| `river` · club | River Lines season | Team kits | League app |
| `ur` · museum | Living city exhibition | Interactive lessons | Touring performance rights |

- **Entry and local access.** Each December, after household orders, the model checks available plant, producer cash and foreign currency. Paid pilots use idle plant first. If necessary they can take slots from planned expansion above the monthly upkeep provision. The model deducts the displaced capital purchase and its machinery imports. See `venture_reallocated_m` in the monthly accounts. Untried applicants get priority, then teams with more paying customers. Prior household spending breaks ties. The annual `trial_budget` caps launch outlays. Sponsors separately cover the first season’s operating loss, which ends the trial. Later unfunded bids stop before delivery. Set `public_only` to true to pay for a local trial without offering exports.
- **Sales.** One prospect per 500 visits, up to `leads`, costs $100 to approach. The model applies `wins` to new prospects and `renew` to prior paying customers. Renewals get priority up to 400 customers. `returns` reduces accepted orders after base production. The national collection policy writes off unpaid deliveries immediately. Only paying buyers can renew. `abroad` charges a percentage of invoiced sales, including unpaid deliveries. The strict import case blocks contracts requiring foreign services.
- **Additional income.** The existing `licences_bn` allocates catalogue sales to rights. The pilots sell additional contracts. Use `overlap` to attribute a percentage of collections to existing business, capped by the corresponding market’s December collections. Firms transfer this part internally and the original selling costs stand. Only the difference reaches the external account. The export levy applies to positive incremental operating profit. No buyer overlap or returns are assumed by default.
- **Production and reuse.** The cost reduction equals 10% times the programme AI quality score plus up to 10% for prior automation investment, saturating at $1bn. It applies only to unit production costs. After tax, `save` sets the percentage held for development. Creators get a quarter of the remainder as earned income, apportioned using the model's earnings weights. Producers retain the rest. A paid renewal qualifies the team to develop the next product. With `reuse` disabled, recreating the underlying work adds 20% to the design cost. Development counts as capital exactly once.
- **Shared facilities.** Each launch, new product or open study needs one of the annual `slots`. Sales of both linked products, a current operating surplus and $100,000 in savings qualify a team to sponsor an open study from the connected proposals. Remaining slots go to the least recently studied destinations, then the sponsor with greater savings. At most one study per sponsor and destination can proceed each season. Set `research` to false to retain the funds instead. Studies, trials and operating work consume local capacity. No automatic expansion or further sales follow a study.

The browser example assumes the local market and facilities already exist. Its eight seasons omit national taxes, competing projects, the renewal requirement for development and the national automation adjustment. Its default cumulative project cash of $867,998 includes the original launch and both development costs. The amount stays outside the national accounts.

## Can the next product keep trading on its own?

Run the [independent customer example](iraq/life/discovery.json) from the repository root.

```sh
python3 -B national --economy --terms national/iraq/life/discovery.json --out national/output/discovery
```

The `palm` pilot stops after 2036. Its inspection design can support an independent offer to tile factories. Filter `trade.csv` by `source` equal to `palm/vision` and compare `source_ready`, `won_bn`, `repeat_bn`, `sold_bn`, `inputs_bn` and `fees_bn` before and after closure. The independent offer keeps customers in 2050. A second proposal depends on the `study/stage` research record. Both need explicit qualification, competitive bids, available plant and a customer. The proposals are specified in advance. The study itself earns no automatic revenue. The independent customers are assumed distinct from the three pilots’ customers.

**Evidence still needed.** Activity visits stand in for local interest. They cannot identify individual repeat customers, unpaid attendance, actual willingness to pay or the effect of offering a new product. Slots and spare capacity valued in dollars cannot establish material availability, skilled hours, venue access, environmental impact or the best competing use. There are no verified rights, buyers, prices or permissions. Each concept needs consent from its creators and affected communities, evidence of repeat use, measured inputs and independent settlement records before scale-up.

The [national tests](test_ventures.py) exercise closed trials, constrained funding, customer losses, reuse, competing teams and ledger changes. For the optional [browser check](../scripts/check_ventures.cjs), run `node scripts/check_ventures.cjs` after generating the report in an environment with Playwright and Chromium. Set `CHROME_PATH` to use an installed Chrome binary. The check covers 1,024 slider combinations, four viewport widths, downloads and both readers.
