# Can Iraq protect the first household order during an oil shock?

[Annual FX review](FX_CONTINUITY.md) · [Housing choices](HOUSING.md) · [All 30 national cases](../docs/data/iraq-response-cases.csv) · [Monthly accounts](../docs/data/iraq-response-months.csv) · [Product changes](../docs/data/iraq-response-tools.csv)

**Test rescheduling before borrowing more.** In this simulation, households receive the full common order every month when producers move work into 10% of the unused off-peak electricity window and redirect some paid tooling. The result survives a replay with the original total borrowing. Eligibility for the common order stays independent of employment. The equipment, consent and metered use needed for this response have yet to be established.

**Housing remains a separate emergency.** The matched borrowing case ends 4,674,968 homes short. Essential electricity falls short in 5 months and estimated care in 288. The simulation cannot establish neighbourhood access, medicine availability or satisfaction with services.

## What failed first?

The starting point is the annual FX review with housing priority and shared facilities. Oil shipments in 2027 fall to 57.6% of the regular path. The run admits no new catalogue receipts, grid projects or technology trials without supporting records. It follows Iraq's full population from January 2027 through December 2050.

The smallest opening FX margin after protected bills is **$10.49bn**. The model pays every requested import bill. The missing domestic deliveries fall in **culture, outings, sports and eating out**. The separate food and clothing checks pass.

- January and February 2027 account for **$1.29m** in missing deliveries. Equipment ordered at year-end arrives too late to help.
- Another **72 months** fail from 2045-01 as the planned mix changes. Missing deliveries total **$13.57bn** at constant prices over the whole period. Each month's shortfall counts even if a later payment clears the claim.

## Two decisions inside the existing budgets

1. **Open a voluntary off-peak window.** Ask workshops and services which tasks can move, such as timed cooling, laundry or computing. Leave essential peak demand, battery charging and existing machine loads in place. Use only the remaining curtailed electricity, uncommitted supply and ordinary unmet load in that month. Water and staffing still limit usable output. The 10% case moves 45.8 GWh a month on average. The model assumes 5,500 GWh a year before prior uses. It adds no generators.
2. **Order tools for the changing mix.** At year-end calculate the highest monthly basic order divided by the ready domestic supply at that month's price. Apply that pressure to each category's larger share in the current and final published orders. These endpoints cover the intervening linear schedule. Move capability from categories above that requirement to gaps in proportion to need. Use only general tooling money left after awarded projects, supplier contracts and existing order responses. The 10% case redirects **$7.15bn** in 2030 to leisure and dining services and to personal care, childcare and household help. It changes the mix from 2031 and reduces future general plant and supplier growth. The conversion assumes one dollar of tooling can redirect one dollar of annual capacity. Test that assumption with actual bids.

**What could be displaced?** The 10% run releases capacity valued at $2.70bn from food at home and $2.12bn from housing services and repairs, among other lines. These are changes to the future production mix. The basic orders stay intact. A kitchen, a repair shop and a childcare centre require different equipment and skills. Verify each proposed conversion and its effect on local food access and maintenance queues before moving the money.

![Missed orders and homes short at eight levels of flexible electricity use](../docs/images/iraq-supply-response.svg)

| Off-peak take-up | Misses, existing tools | Misses, forward tools | Homes short, existing | Homes short, forward | Forward tools, $bn |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0% | 74 | 7 | 4,956,318 | 5,078,088 | 7.15 |
| 2% | 73 | 5 | 4,875,348 | 4,988,030 | 7.12 |
| 5% | 48 | 1 | 4,229,926 | 4,748,197 | 7.11 |
| 10% | 48 | 0 | 4,142,440 | 4,536,309 | 7.15 |
| 25% | 36 | 0 | 3,643,741 | 3,555,238 | 7.13 |
| 50% | 0 | 0 | 1,129,626 | 1,233,061 | 6.87 |
| 75% | 0 | 0 | 11,689 | 0 | 6.59 |
| 100% | 0 | 0 | 174,543 | 477,112 | 4.52 |

The percentages are tests of participation, with no prescribed target. At 10%, rescheduling alone leaves 48 misses. Forward tooling alone leaves 7. At 50%, rescheduling alone already clears the orders and leaves fewer homes short than adding forward tooling. Keep the option to leave the general investment budget intact.

## What it costs

| Oil disruption | Grid bill, bn IQD | Borrowed and repaid, $bn | Interest, $bn | Closing FX, $bn | Imports in 2050, $bn | Homes short in 2050 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 0 | 204.78 | 44.98 | 18.64 | 36.04 | 4,956,318 |
| 10% | 429.0 | 207.97 | 45.69 | 16.46 | 37.25 | 4,536,309 |
| 10%, matched draw | 429.0 | 204.78 | 45.05 | 14.78 | 38.33 | 4,674,968 |
| 75% | 3,217.5 | 210.16 | 46.19 | 34.71 | 28.68 | 0 |
| 75%, matched draw | 3,217.5 | 204.78 | 45.09 | 34.46 | 28.81 | 0 |
| 100% | 4,290.0 | 210.16 | 46.19 | 35.19 | 32.97 | 477,112 |

All response rows here include forward tooling. The grid bills and equipment loan flows cover all 24 years. Producers pay grid operators from existing IQD at the [assumed grid price](inputs/technology.json) of $0.025/kWh and [accounting rate](inputs/anchors.json) of 1,300 IQD per dollar. No new IQD is issued for shifting work. Issuance still requires eligible deliveries. The bill excludes any new metering, shift premium or connection work. Those need local quotes. The budget keeps the original tooling import split pending supplier bills.

The ordinary credit rule allows borrowing to change with investment. For the matched comparison alone, the equipment line equals the amount drawn in the disrupted reference run. Each path recalculates repayments, interest and actual deliveries. Every listed path repays the principal. Balances remaining in 2050 give no assurance of later FX receipts.

## Keep the household consequences visible

| Path | Take-up | Residents, m | Total purchases, $bn | Per person, $ | Misses | Homes short | Years short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard oil | 0% | 71.93 | 329.98 | 4,588 | 0 | 0 | 17 |
| Standard oil | 10% | 71.93 | 331.98 | 4,615 | 0 | 0 | 17 |
| Standard oil | 75% | 71.93 | 364.47 | 5,067 | 0 | 0 | 16 |
| Disruption | 0% | 71.93 | 304.77 | 4,237 | 74 | 4,956,318 | 24 |
| Disruption | 10% | 71.93 | 309.25 | 4,299 | 0 | 4,536,309 | 24 |
| Disruption | 75% | 71.93 | 323.62 | 4,499 | 0 | 0 | 22 |
| Lower population | 0% | 64.49 | 349.45 | 5,418 | 0 | 0 | 16 |
| Lower population | 10% | 64.49 | 396.69 | 6,151 | 0 | 0 | 16 |
| Lower population | 75% | 64.49 | 356.34 | 5,525 | 0 | 710,223 | 18 |

Purchases, population and homes refer to 2050. Missed months and years with a housing shortage cover the entire run. The 0% rows retain existing tooling. The other rows include forward tooling. The lower path changes only the population assumption under disrupted oil to the existing annual 1% birth decline case.

At 75% take-up under disruption, housing is short in **22 years**, including 276,820 homes in 2049, before the gap closes in 2050. At 100% the closing gap returns, even though the sum of year-end shortages falls from 24.85 to 21.61 million home-years. The timing of construction matters. A single closing balance cannot tell families how long they waited.

## Check the offer before commissioning

Obtain the operator's agreement, optional working arrangements, feeder readings and proof that a task otherwise unmet at peak was completed off peak. Confirm quality, delivery time, staffing, water, safety and the effect on neighbours. A national energy balance cannot show whether a particular workshop is connected or whether the same service can move in time.

Run `python3 -B scripts/supply_response.py --meter-book /private/path.json` with a private JSON list. Use one record per meter-month with `meter`, `year`, `month`, unique `offer_ref` and `reading_ref`, `consent` and `verified` set to true, and nonnegative `approved_kwh`, `baseline_kwh`, `measured_kwh` and `displaced_kwh`. Check references externally. Eligible work is the smallest of approved volume, displaced demand and the positive increase over baseline. The national dispatch checks still apply. Missing months receive zero. The command prints aggregate results with and without forward tooling and writes no files. No meter records are supplied with this study.

Rebuild with `python3 -B scripts/supply_response.py` or verify with `--check`. The [scheduling rules](iraq/life/resilience.py) feed [monthly settlement](iraq/life/settlement.py). The [audit](iraq/audit.py) checks energy, plant capability, tool budgets and payments. The monthly ledger shows the disrupted reference and the 10% and 75% responses under ordinary credit. The product ledger lists shortages and categories gaining or releasing capacity in those runs. Money columns ending in `_m` or `_bn` use millions or billions of 2024 USD equivalent unless marked IQD. Residents are millions of people. The real shortfall removes retail price changes. Capacity is potential supply and purchases record actual use.
