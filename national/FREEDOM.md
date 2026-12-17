# Human freedom and prosperity

Start with [ten everyday needs](EVERYDAY.md) and compare the different service offers, financing and visitor routes in the reader. The work comparison below covers one part of that assessment.

[National guide](README.md) · [Open Iraq](GATEWAY.md) · [Offline reader](../docs/iraq-freedom.html) · [International discussion guide](../docs/iraq-public-discussion.md)

<!-- begin freedom -->

**If a workshop can finish five days of orders in four, who gets the fifth day?** The flexible case lets private workers offer fewer hours when last year's workload left room. The basic domestic order is independent of both employment and the common dividend.

| National case | 80% from¹ | Paid h/person | Use $/person | Basic IQD | Dividend IQD | Basic gaps | Foundation months |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Open Iraq | Full offer | 325.0 | 53,059 | 239,335 | 367,243 | 0 | 145 |
| Flexible hours | 2048 | 324.3 | 52,691 | 239,407 | 365,676 | 0 | 145 |
| Earlier AI and robotics | Full offer | 282.4 | 63,103 | 250,517 | 505,086 | 0 | 145 |
| Earlier AI with flexible hours | 2029 | 282.4 | 63,103 | 250,517 | 505,086 | 0 | 145 |

¹ First year at four-fifths availability through 2050. Paid hours and household purchases are annual 2050 values per resident, including children. The IQD columns are December 2050 amounts per resident. Basic gaps count missed months out of 288. Foundation months count those with the basic order, housing, water and essential electricity together. Local access, actual leisure and happiness remain unknown.

With four-fifths availability from the start, the run stops because 2050-01 needs an additional USD 719.287m to cover protected production inputs. Compare the two earlier technology runs. The smaller offer leaves paid time unchanged when firms already need fewer hours. Reaching the preferred schedule alone cannot establish that people gained a day off.

<!-- end freedom -->

## What changes in the experiments

The [case definitions](../scripts/gateway.py) use the same 2027–2050 Open Iraq model, population and domestic entitlement. Every complete run settles the whole country for 288 months. The [case table](../docs/data/iraq-gateway-cases.csv) gives the first funding error when a run stops. The [annual file](../docs/data/iraq-gateway-annual.csv) contains only complete runs. The reader offers the following comparisons.

- **Four fifths from opening** tests a voluntary offer of 80% of conventional private hours from 2027. **Earlier AI with four fifths from opening** repeats that test on the earlier AI and robotics calendar. A day in five is the question being tested. It imposes no rule on the reference case.
- **Flexible hours** uses the same preference with workers willing to adjust their offers as orders change. Divide last year’s private hours required for the full requested workload, including equipment support, by last year’s conventional private hours offered. The new availability share is the greater of that ratio and the preferred share, up to 100%. With no prior offer, start with full availability. This response can reverse. Current shifts still compete for labour and equipment. Unfilled demand feeds back into the next round.
- **Earlier AI with flexible hours** changes the technology calendar only relative to Flexible hours. Compare the earlier AI case with and without flexible hours before attributing any gain to a shorter week. AI and robotics move together in both earlier cases.
- **Retain current surplus** and **Reserve all eligible surplus** change only the share of the current eligible operating surplus set aside as the equal cash dividend, to 0% and 100%. Both retain the common domestic order, wage protection and the separate use of old producer balances. They are stress tests. The comparison cannot establish an optimal payout.

To try a different voluntary offer, start from fresh terms and replay the country from the repository root.

```sh
PYTHONPATH=national python3 -B - <<'PY'
from iraq.life import gateway_terms, replay
from iraq.life.security import assess
t = gateway_terms()
t["policy"]["take_up"] = 4 / 5
t["policy"]["gateway"]["flexible_hours"] = True
r = replay(**t)
print(assess(r)["short_months"])
PY
```

## Who received the gain?

Read annual flows, December snapshots and outstanding obligations separately. All USD values use constant 2024 prices. The national translation is IQD 1,300 per USD. A domestic balance carries no automatic claim on foreign reserves.

- **Resident provision.** The basic order records qualifying domestic deliveries. The dividend comes from reserved operating cash. Household purchases also draw on wages and balances. Check the local price, household quantities, gaps in power, water, care and housing, and the [physical test](HANDOVER.md) before drawing conclusions about security.
- **Time.** The staffing identity is offered private hours = declined + assigned + willing hours unused. The second identity is required workload = conventional task hours served − gross automation savings + support + reassignment + additional care hires. Hours of unmet task demand are reported separately. Actual total paid hours come from each month’s funded payroll, summed for the year and divided by residents. One FTE is a workload unit. No identity establishes individual job losses, unpaid care, time freely chosen or happiness.
- **Resident receipt.** The [national account](iraq/life/freedom.py) reconciles monthly owner claims, deductions and protected obligations against positive operating cash. A senior arrear blocks the optional reserve. Apply the rule month by month because deficits and positive balances cannot simply be netted across the year. Opening payable + new dividend reserves = payments + closing payable. Count the December reserve in the next January payment. Attribution to individual publicly financed machines requires separate asset ledgers.
- **Human development.** HDI and life expectancy are [conditional on service assumptions](../docs/iraq-human-development.md). Equivalent hours of culture and learning describe delivered services. Direct surveys and access records are needed to measure satisfaction, chosen time, unmet needs and the time required to start a company. National invoice value does not identify who owns the underlying technology.

## Where could a new enterprise start?

The [capability register](../docs/data/iraq-gateway-capabilities.csv) follows 60 products for 24 years in **Open Iraq**. It protects requests up to installed capacity, including unsuccessful deliveries. It subtracts the specialists required for existing requests from product-specific qualifications and screens the remaining capacity against the resulting staff balance. Eligible lines share the remaining network units in proportion to their requirements. Existing orders retain the network slots committed before later payment or input failures.

Values are annual equivalents in billions of 2024 USD. The register only covers the export catalogue. It cannot identify spare hours in a particular workshop. A match on a material or qualification is a lead for investigation. Check machine specifications, training, consent, energy, water, compatible materials and customers before booking anything. The calculation adds no receipts to GDP and issues no IQD.

## How to cost a proposal

Choose a proposal and a year in the reader. Enter the portfolio’s domestic quotes in billions of IQD and external quotes in millions of USD. Changing years holds those quotes constant. Shared budgets are compared with the sum of bids in each purpose. A positive shortfall in either currency stays visible. A blank quote counts as no request.

The four public purposes already pay contracts in the national ledger. Allocate each month’s domestic and foreign invoices across purposes using that month’s programme weights, then sum the twelve months. Reusing funds would displace existing work. This is an annual opportunity cost test, with no claim of spare cash or new appropriations. It cannot validate monthly liquidity or a contract. The financing category and contextual indicator for each proposed trial are [editable assumptions](../scripts/freedom.json). The reader keeps quotes in memory and sends nothing.

Confirm an applicant, itemised bid, capacity, rights, independent acceptance test and repeat customer or public benefit before changing the production path. Publish negative findings. Leave missing evidence unknown. The [discussion guide](../docs/iraq-public-discussion.md) sets out how to repeat a test abroad using the other country’s complete baseline.

## Rebuild and audit

Run `python3 -B scripts/gateway.py` from the root. Add `--check` to compare all generated tables, the reader and both guides with a fresh national replay. For layout work only, `python3 -B scripts/freedom_reader.py` renders the saved CSVs. Run `cd national && python3 -B -m unittest test_freedom test_gateway` for the account checks. With Playwright and Chrome available, `node scripts/check_freedom.cjs` exercises the offline controls and narrow layouts.
