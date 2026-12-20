# Can Iraq produce the equipment for its next factories?

[Current national model](README.md) · [Technology paths](TECHNOLOGY.md) · [20 national cases](../docs/data/iraq-machine-cases.csv) · [Annual accounts](../docs/data/iraq-machine-annual.csv) · [Machine industries](../docs/data/iraq-machine-plants.csv)

**Iraq can start with imported equipment and build machines that help produce their own successors.** In this scenario the first Iraqi precision tools are delivered in 2032. They help produce other machinery in 2033. In 2034 the precision line itself delivers $1.02bn of tools made using earlier Iraqi equipment. The equipment acquired in a year cannot produce anything until the following year.

The model follows all residents for 288 months in the [staged AI and robotics handover](TECHNOLOGY.md), unless financing fails earlier. It adds production records for six machinery lines in the national supplier ledger. A line represents an industry. Iraq has no verified plant inventory, cycle times, inspected production or customer contracts in these inputs. The figures are conditional calculations in constant 2024 prices.

![Precision-tool orders and the part produced using earlier domestic machinery](../docs/images/iraq-machine-tools.svg)

[Test the machinery assumption against paid trials](FIELDWORK.md#paid-trials-before-production-expands). The [matched comparison](../NATIONAL_RECORD.md#what-would-need-to-be-demonstrated) includes the opening and closing national payroll and the effect of absent production records on residents’ dividends.

## What residents gain

The common order clears every month in the Iraqi toolmaking case. In December 2050 it pays **248,292 IQD per resident** independently of work. A separate share of net operating surplus pays **430,859 IQD**. Annual household purchases of $58,586 per person include all funding sources. Paid work amounts to 346 hours per resident during 2050 and 15.56 million full-time equivalents in December. The conditional human development index reaches 0.849.

The wider national test for the basket, housing, care, services, water and essential power holds continuously from January 2039. It still takes [local delivery and waiting-time evidence](FIELDWORK.md) to establish actual access. With half the private hours offered from 2035, the basket still clears, continuous wider provision moves to February 2042 and annual purchases fall to $34,156.

A faster technology path exposed a gap. In January 2050 the original order buys 19.9875 kg of the 20 kg monthly staple mix for residents receiving the ordinary amount. The financial claim clears. The [quantity check](iraq/life/necessities.py) fails. In this extension, the common order at the existing protected mix must cover both the staple mix and the monthly clothing allowance. Each required quantity times its unit price divided by its share gives a minimum order value. Use the larger minimum, count the existing choice amount once and price care separately. A short delivery still produces an unmet claim. The faster run now clears all 288 months. Removing the January food supply still causes a failure.

## What the workshops would do

The locations come from the [domestic bid catalogue](iraq/life/data/competition.json). The work and tests below are proposed procurement steps. Orders, deliveries and plant capital describe the 2050 model year in billions of 2024 dollars.

<!-- begin machine-lines -->

| Industry and location | Proposed work and acceptance test | Orders | Iraqi deliveries | Made on Iraqi tools | Plant capital |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pumps and irrigation controls in Maysan | Machine housings and seals. Measure water delivered per kWh at a specified head. | 130.54 | 112.90 | 97.83 | 35.18 |
| Food sorting and packing lines in Babil | Build conveyors, optical grading stations and packing fixtures. Track rejected dates and downtime per shift. | 103.64 | 89.83 | 77.91 | 31.88 |
| Electrical drives and cooling in Wasit | Integrate motors, motor controls and cooling assemblies. Test a replacement drive under load and restore control without remote access. | 236.60 | 204.08 | 176.76 | 80.11 |
| Panel assembly and inverters in Wasit | Build test fixtures, frames and controller cabinets. Record yield, service life and warranty costs. | 74.86 | 64.61 | 55.94 | 29.71 |
| Precision machine tools in Baghdad and Mosul | Machine fixtures, replaceable cutting heads and spindles. Demonstrate tolerances after a tool change. | 103.93 | 89.62 | 77.56 | 38.08 |
| Advanced processor fabrication in Baghdad | Require evidence of process yield, utilities and buyers before investment. This bid stays above the model's domestic allowance. | 122.19 | 0.00 | 0.00 | 0.00 |

<!-- end machine-lines -->

**Trace the first orders.** The 2029 investment uses $66.9m of imported tool and drive hardware. In 2031 the precision line wins its first investment. In 2032 all its $3.95bn of output comes from imported tools. Of the $0.44bn in new precision equipment required across the six machine industries that year, $0.43bn is domestically made. Those machines can work in 2033. The next round of precision-line investment in 2033 brings Iraqi-made machinery onto that line in 2034.

## How a sale becomes productive equipment

1. **Start with paid orders.** The monthly settlement divides machinery purchases into screened and general lots. The six screened lots share 40% of the eligible tender according to the household demand recipes. Additional contingent machinery orders stay in the general account. The other supplier channels, industrial credit programme and [technology installation accounts](TECHNOLOGY.md) continue to operate.
2. **Use installed capacity first.** Each month a supplier can fill orders only with operating capacity, staffed production, available electricity and process water. Existing task and grid needs are protected. The previous peak machine-shop request informs the next grid bid. Unfilled lots retain their foreign invoice. Deliveries feed the ordinary supplier, trade and household accounts.
3. **Price the next line.** The national capital budget has already paid for tooling. Household adaptations and processing plants keep their earlier claims. Precision tools and drives bid first for the remaining money. The reference plan carries the most recent annual change in paid orders forward one year, with zero as the lowest possible quantity. Continuing rated plant is deducted, including retirements and maintenance losses. The forecast earns no income. The price-only and last-orders cases test the value of these choices.
4. **Match equipment to purchases.** After excluding the task and grid share, a machine line needs both precision tools and electrical drives from the remaining paid lots. Each line takes the achieved domestic fraction of each lot. The rest arrives as finished imports. The machinery ledger assigns 12% raw and 5% advanced imported content to local orders. Every award reduces the remaining physical bill and available capital. The purchase creates no second equipment invoice or FX saving.
5. **Commission and maintain.** A unit of plant equipped with an imported tool uses the imported service profile. Locally assembled tools can enter the manufacturing profile to the extent that Iraqi drives are available. The share also able to operate independently follows the opening managed share in the technology fleet. This is a proxy for engineering ability. Supplier operating rights, staff credentials and plant-level acceptance remain unverified.
6. **Follow each generation.** The [machinery ledger](iraq/life/machine_tools.py) tracks each installation through wear, disruption and retirement. Delivery attributed to Iraqi tools follows their share of productive capacity used on each line. An Iraqi tool used by another Iraqi toolmaker is counted once as a sale. Subsequent output earns a new sale only upon delivery. The simulation has no machine serial numbers.

## Which strategy works under different conditions?

The first three columns after the case name are annual 2050 deliveries. “On Iraqi tools” is the subset of precision deliveries made using domestically supplied tools. “Six lines” includes the precision line. Cumulative FX covers builders' machinery purchases from 2027 through 2050. Purchases per resident are annual 2050 values. The last two columns cover the full period. “Provision from” is the first month after the final failure of the wider national supply test. The empty order book stops early and has no 2050 values.

<!-- begin machine-tools -->

| Machine policy | Precision tools, $bn | On Iraqi tools, $bn | Six lines, $bn | Cumulative machinery FX, $bn | Purchases each, $ | Basic gaps, months | Provision from |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Iraqi toolmaking | 89.6 | 77.6 | 561.0 | 3,276.2 | 58,586 | 0 | 2039-01 |
| Import precision tools | 0.0 | 0.0 | 490.0 | 3,536.3 | 58,871 | 0 | 2039-01 |
| Local assembly | 93.5 | 83.6 | 585.3 | 3,197.6 | 58,513 | 0 | 2039-01 |
| Price ranking alone | 89.7 | 77.7 | 561.4 | 3,277.1 | 58,638 | 0 | 2039-01 |
| Last orders only | 75.4 | 56.3 | 475.0 | 3,577.1 | 58,900 | 0 | 2039-01 |
| Price ranking and last orders | 75.4 | 56.4 | 474.9 | 3,577.2 | 58,900 | 0 | 2039-01 |
| Twice the machining | 89.5 | 77.5 | 560.4 | 3,273.2 | 58,498 | 0 | 2039-01 |
| Four times the machining | 0.0 | 0.0 | 415.2 | 3,796.6 | 58,973 | 0 | 2039-01 |
| Four times machining, wider allowance | 89.1 | 77.1 | 558.1 | 3,261.9 | 58,213 | 0 | 2039-01 |
| Parity required | 0.0 | 0.0 | 104.6 | 4,887.1 | 59,076 | 0 | 2038-12 |
| Half the buyers | 76.8 | 66.6 | 481.0 | 2,930.8 | 55,025 | 0 | 2039-02 |
| No documented orders | — | — | — | — | — | — | 2050-01 needs an additional USD 718.188m to cover protected production inputs |
| Half private hours from 2035 | 54.4 | 46.8 | 340.4 | 2,144.5 | 34,156 | 0 | 2042-02 |
| No added automation scope | 55.8 | 48.4 | 348.9 | 2,501.6 | 39,657 | 0 | 2039-01 |
| Imported tools, chip shock | 0.0 | 0.0 | 52.1 | 2,937.4 | 26,963 | 0 | 2047-09 |
| Assembly, chip shock | 11.5 | 4.1 | 72.0 | 2,874.8 | 27,580 | 0 | 2047-09 |
| Iraqi toolmaking, chip shock | 14.7 | 7.8 | 91.8 | 2,819.9 | 28,148 | 0 | 2047-09 |
| Wider trade disruption | 0.0 | 0.0 | 2.8 | 843.3 | 12,046 | 11 | Never |
| Faster, financial rule only | 104.8 | 91.0 | 655.6 | 3,781.7 | 70,216 | 1 | 2050-02 |
| Faster AI and robots | 104.8 | 91.0 | 655.6 | 3,781.7 | 70,216 | 0 | 2046-09 |

<!-- end machine-tools -->

**Resilience has a cost.** With ordinary supply the assembly case buys the least foreign machinery. The [existing engineering assumptions](adaptive/routes.json) give it 96% initial availability, compared with 94% for local manufacturing and 92% for independent control. The latter approaches last longer and depend less on external parts, chips and software. With the [chip and software interruption](adaptive/worlds.json), output across the six lines reaches $91.84bn under management, $71.97bn with assembly and $52.06bn with imported tools. The wider trade interruption still causes 11 missed basic months.

**Saving FX and improving household consumption are different tests.** Compared with importing precision tools, the staged Iraqi case reduces cumulative builder machinery FX by $260.05bn and total national imports by $234.15bn. Other purchases change in response. Annual household purchases per person in 2050 fall by $285. These are differences between two national economies. They do not constitute a distributable fund. The [staged credit rule](TECHNOLOGY.md#reconcile-the-fx-and-credit-accounts) draws $169.38bn and repays the principal. Eight months remain exposed if import costs must be settled before current receipts arrive.

**The economic screen matters.** The inherited domestic allowance accepts prices up to 20% over the comparator. Insisting on parity eliminates the Iraqi precision line in this run. Quadrupling the machining requirement also pushes that line outside the allowance. A 30% sensitivity restores it at greater investment cost. These percentages are policy tests. A planner would need actual delivered quotes, production yields, lifetime service costs and the consequences of interruption before accepting a premium. Neither a high aggregate domestic share nor a low import bill alone qualifies an investment.

## Annual plant budgets

All six industries draw from the same domestic tooling budget. Plant capital includes the two equipment columns. Their IQD amount is local content, valued at the model rate of 1,300 IQD per dollar. FX includes finished imports and the foreign content of domestic purchases. The rest of plant capital covers other equipment, facilities and installation in the existing builder account. The model does not split that remainder by plant and currency. Hours are millions of productive machine-hours. A 2050 purchase can only add output beyond the horizon.

<!-- begin machine-budget -->

| Year | Plant capital, $bn | Tools and drives, IQD tn | Tools and drives, $m FX | Hours, m | Power, GWh | Water, million m³ | Precision tools, $bn | On Iraqi tools, $bn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 0.00 | 0.000 | 0.0 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 |
| 2028 | 0.00 | 0.000 | 0.0 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 |
| 2029 | 1.14 | 0.000 | 66.9 | 0.00 | 0.0 | 0.00 | 0.00 | 0.00 |
| 2030 | 11.55 | 0.003 | 702.7 | 0.03 | 0.7 | 0.01 | 0.00 | 0.00 |
| 2031 | 26.62 | 0.695 | 1,227.1 | 3.22 | 93.5 | 0.77 | 0.00 | 0.00 |
| 2032 | 15.11 | 0.983 | 181.3 | 10.03 | 291.3 | 2.40 | 3.95 | 0.00 |
| 2033 | 20.85 | 1.266 | 424.7 | 15.33 | 443.9 | 3.66 | 4.43 | 0.00 |
| 2034 | 0.00 | 0.000 | 0.0 | 15.46 | 446.6 | 3.69 | 4.40 | 1.02 |
| 2035 | 3.08 | 0.216 | 40.3 | 19.13 | 552.8 | 4.57 | 5.49 | 1.27 |
| 2036 | 15.50 | 1.015 | 282.9 | 21.45 | 619.5 | 5.12 | 6.25 | 1.73 |
| 2037 | 33.26 | 2.036 | 706.0 | 26.48 | 763.7 | 6.32 | 7.80 | 3.03 |
| 2038 | 22.89 | 1.532 | 377.5 | 35.97 | 1,034.8 | 8.59 | 10.68 | 5.47 |
| 2039 | 30.29 | 1.983 | 549.5 | 42.55 | 1,222.1 | 10.16 | 12.76 | 7.39 |
| 2040 | 28.30 | 1.882 | 487.1 | 51.16 | 1,467.0 | 12.21 | 15.50 | 9.85 |
| 2041 | 45.28 | 2.945 | 834.7 | 58.73 | 1,682.0 | 14.02 | 17.96 | 12.11 |
| 2042 | 67.91 | 4.483 | 1,297.9 | 68.77 | 1,965.6 | 16.42 | 21.16 | 14.95 |
| 2043 | 50.48 | 3.303 | 926.5 | 81.67 | 2,327.3 | 19.50 | 25.56 | 22.24 |
| 2044 | 72.85 | 4.733 | 1,339.8 | 95.73 | 2,725.9 | 22.85 | 30.23 | 26.33 |
| 2045 | 81.73 | 5.326 | 1,541.7 | 112.11 | 3,188.4 | 26.76 | 35.56 | 31.22 |
| 2046 | 86.95 | 5.618 | 1,685.3 | 131.25 | 3,729.3 | 31.33 | 42.01 | 36.67 |
| 2047 | 107.83 | 6.949 | 2,108.8 | 155.46 | 4,415.9 | 37.11 | 50.26 | 43.75 |
| 2048 | 145.71 | 9.359 | 2,897.3 | 185.06 | 5,254.0 | 44.18 | 60.43 | 52.54 |
| 2049 | 180.71 | 11.631 | 3,594.4 | 222.80 | 6,321.6 | 53.18 | 73.45 | 63.89 |
| 2050 | 214.96 | 13.903 | 4,245.6 | 269.30 | 7,637.9 | 64.28 | 89.62 | 77.56 |

<!-- end machine-budget -->

## Reconcile the machinery account

In 2050 builders order $1,929.38bn of machinery. The model allocates $210.71bn to finished imports and $292.17bn to foreign content in domestic orders. Together they require $502.88bn of FX. Iraqi value in the same invoices is 1,854.45 trillion IQD. Only part of this activity has named supplier lines. The 2050 production of $561.04bn in the six industries includes $486.00bn made using earlier Iraqi equipment.

[Annual national accounts](../docs/data/iraq-machine-annual.csv) distinguish three uses of the machinery budget. The six industries buy precision tools and drives containing 13.90 trillion IQD of local content and $4.25bn of foreign costs in 2050. The separate AI and robotics equipment installations cost 3.85 and 16.56 trillion IQD locally and $0.48bn and $2.27bn abroad respectively. Those system values include local installation. Their imported parts are already inside their FX costs. The national supplier pool links these uses, without tracing any particular drive to a particular server or robot.

### The largest engineering uncertainty

The [input catalogue](iraq/life/data/competition.json) specifies an 8% precision share and a 9% electrical drive share before household demand reweights tenders. For each dollar of new annual capacity the test uses the existing $1.50 parity cost and 40% equipment fraction. Multiplying the three terms gives $0.048 in precision tools and $0.054 in drives. The [machinery profile](adaptive/routes.json) associates $155m of tooling with 1.55 million conforming machine-hours a year. Together these imply **480 hours per $1m of output**, or about **$2,083 of sales per machine-hour**. This is an implied sales value including inputs and other labour. It has no field validation. Doubling or quadrupling the hours also changes the tool bill and the bid price.

The [engineering engine](engine/technology/capability.py) accounts for lost availability, age, heat, supply disruption and service life. The model meters plant power and water against remaining national resources, with operating labour and maintenance inside aggregate production and renewal accounts. It lacks a separate roster of qualified machinists and a site-by-site electricity connection study. The proposed 7,638 GWh and 64.28 million cubic metres used in 2050, the implied throughput and the [buyer assumptions](../docs/iraq-calibration.md) need independent evidence. Enter actual metered hours, accepted units, imported parts invoices, failure rates and repeat orders before relying on the scale.

## Rebuild the comparison

Run these commands from the repository root with new output directories.

```sh
python3 -B national --machine-tools --out machine-run
python3 -B national --economy --terms docs/data/iraq-machine-terms.json --out machine-replay
python3 -B scripts/machine_tools.py --check
(cd national && python3 -B -m unittest test_machine_tools)
```

Edit a copy of the [terms](../docs/data/iraq-machine-terms.json) to vary `policy.machine_tools` and `policy.protect_quantities`. Procurement applies only to the precision equipment used by the named machine industries. In the imported comparison, the domestic precision production bid is disabled and other suppliers can still build machinery with imported tools. The earlier [technology comparison](TECHNOLOGY.md) keeps its original policies.

[The generator](../scripts/machine_tools.py) rebuilds the chart, tables and data without `--check`. The [cases file](../docs/data/iraq-machine-cases.csv) combines the final year with cumulative measures prefixed by `all_`, the two first delivery years and coverage tests. There are 456 annual rows for 19 completed cases and 144 line-years in the [reference industry file](../docs/data/iraq-machine-plants.csv). A single replay writes the same industry ledger as `programme_machine_tools.csv`. Its audits check the earlier invoices, operating capacity, retirement, service by origin, utilities and the two equipment bills.
