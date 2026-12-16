# Iraqi equipment for essential services

**What happens when a care team gets a better tool?** In the national simulation, meal rounds use packing and routing equipment, workshops test mobility aids, and referral teams match requests to available services. If the equipment works, the team can fulfil more requests or take shorter shifts. A purchase alone earns no time off and counts as no care.

[National comparison](../README.md#can-iraqi-service-equipment-give-people-more-time) · [Annual budgets](data/iraq-service-equipment-years.csv) · [Monthly accounts](data/iraq-service-equipment-months.csv) · [All 2,256 orders](data/iraq-service-equipment-orders.csv) · [Staffing choices by year](data/iraq-service-shifts.csv)

## What improved and what remains open?

All four modelled household groups receive the basic entitlement in all 288 months of the combined plan. The model still cannot establish joint access to essential services at each address. In 2050 the plan delivers 60.96% of estimated care, up from 59.71% in [Physical provision](iraq-provision.md). About **6.59 billion equivalent care hours** remain unmet. Staff availability is the main constraint on supplementary care in 285 of the 288 months.

Domestic production makes the biggest difference to foreign purchasing. On the 94 named service contracts, FX spending falls from $157.41bn to $94.94bn over the full period. With routine automation alone it rises to $163.59bn. An imported tool can solve a staffing problem and make the foreign cash problem worse.

Average paid work across the economy rises from 261.1 to 261.5 hours per adult in 2050 in the combined case. Time saved on one task can support additional output elsewhere. These are national averages, not hours worked by an individual carer.

### How shorter shifts work

The service team chooses how much of the newly saved routine time on **additional paid care** to take back. The default uses available hours to meet outstanding demand. A separate [half-time-off scenario](data/iraq-service-time-off.json) allocates half of those savings to shorter shifts. It returns **88.73 million hours in 2050**, delivers 60.35% of care need and records 259.8 paid hours per adult. All three numbers describe the same simulation. The 88.73 million is the direct rota change, while paid hours per adult also reflect changes elsewhere in the economy.

For example, if a group of paid orders requires 90 hours after equipment saves ten and staff choose half the saving as leave, it needs 95 available hours. If power or materials permit only half the work, the team works 45 hours and takes 2.5 hours back. No new salary or income condition is posted. The ordinary service allocation and entitlement stay in place.

A fixed 98% staffing offer lowers care relative to the physical plan in four early years. Tying shorter shifts to realised savings avoids that loss in every year of the tested alternatives. Results remain sensitive to the share of released public hours that people are willing and qualified to offer in the first place. At 50% availability the combined plan delivers only 32.26% of estimated care in 2050.

## What service teams buy

The table shows the 12 routines tested with specialist support in 2050. The remaining FX column includes the contract’s consumables, imported equipment and foreign inputs in Iraqi awards. The [full register](data/iraq-service-equipment-orders.csv) covers all 94 annual service lines, including those with no additional automation.

<!-- begin routines -->

| Service | Equipment | Additional routine hours, millions | Iraqi award $m | Remaining FX $m |
| --- | ---: | ---: | ---: | ---: |
| Mobility aid repairs | Mobility aid fixtures and test benches | 26.519 | 837.98 | 400.91 |
| Neighbour meal rounds | Meal packing and route dispatch | 99.102 | 733.34 | 669.43 |
| Care service navigation | Accessible booking and referral tools | 59.234 | 949.39 | 290.90 |
| Accessible lesson editions | Captioning and transcription tools | 0.155 | 22.84 | 6.84 |
| Date grading workshops | Inspection and grading equipment | 0.106 | 13.08 | 5.39 |
| Grower order matching | Order matching and routing tools | 0.197 | 22.73 | 6.95 |
| Accessible recycling rounds | Collection routing equipment | 0.048 | 14.00 | 4.89 |
| Workshop energy review | Meter readers and diagnostic tools | 0.113 | 16.31 | 4.93 |
| Shared minibus bookings | Trip scheduling tools | 0.101 | 23.66 | 7.12 |
| Family archive sessions | Archive scanners and indexing tools | 0.208 | 17.61 | 5.48 |
| Reviewed form translation | Translation and review tools | 0.122 | 22.81 | 6.84 |
| Community notice boards | Multilingual publishing tools | 0.249 | 12.66 | 4.69 |

<!-- end routines -->

The [activity catalogue](../national/society/activities.csv) sets the routine share of a service. The [task engine](../national/engine/technology/tasks.py) measures time saved after errors, downtime and review. The service uses the better of the ordinary and relevant specialist rates on eligible paid work. Routine time transferred from a voluntary role to paid cover can also qualify, once. The model preserves existing contact and supervision assumptions for home visits, respite, play and peer support. The new equipment never turns an unfilled volunteer shift into delivered care.

Service providers rent equipment by use at the existing simulated price of $1 per machine hour, with 0.25 kWh per hour in addition to ordinary power. Those rentals are separate from purchases of capital equipment. The installed national fleet indicates demonstrated capability. It does not supply an unlimited stock of free devices. Each order must have spending authority, staff, power, water, materials and FX. The model still assumes imported rentals are available when funded.

## Annual budgets

In 2050 the 94 contracts cost $26.66bn at constant 2024 prices. The local share is 31.16 trillion IQD and foreign spending is $2.69bn. The following steps reconcile the bill.

1. Start with $7.15bn in replaceable equipment purchases, comprising 60% of capital rentals and the full automation fee. The rest of the capital rental is already domestic.
2. Match each contract to a production capability. The opening Iraqi-managed share of that task’s installed equipment determines eligibility. New orders cannot qualify themselves. This is a proxy for know-how. Actual suppliers would need product tests and customer acceptance.
3. Share available tooling and staffed plant with other national orders. Iraq supplies $6.35bn of the eligible invoice. At the existing sourcing assumptions, 12% pays for imported raw inputs and 5% for advanced parts. The remaining $5.27bn is domestic value.
4. Combine approximately $762m of imported raw materials, $317m of advanced parts, $805m of imported finished equipment and $807m of service consumables. The original gross offer stays in the opening FX test. A local award releases FX at settlement. It cannot retrospectively fund an earlier transaction.

The $5.27bn saving compares the **same delivered orders** with imported equipment. The difference between the two national service plans is $4.95bn in 2050 because volumes, staffing and other bills also change. Total national imports across all sectors fall by about $0.76bn in that year. The figures measure different things and cannot be added together.

All programme amounts below are subsets of the existing public account. Local IQD uses the model conversion of 1,300 IQD per USD. It records invoice value and does not automatically create new currency. Raw and parts columns refer to the Iraqi equipment awards, which first appear in 2031.

<!-- begin bills -->

| Year | Local IQD tn | Service FX $bn | Iraqi awards $bn | Raw FX $bn | Parts FX $bn | Care % | Paid h/adult |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 13.79 | 1.74 | 0 | 0 | 0 | 15.71 | 492.4 |
| 2028 | 14.86 | 2.34 | 0 | 0 | 0 | 23.78 | 464.8 |
| 2029 | 16.62 | 3.45 | 0 | 0 | 0 | 37.86 | 408.8 |
| 2030 | 18.84 | 5.02 | 0 | 0 | 0 | 55.65 | 354.4 |
| 2031 | 20.93 | 6.51 | 0.05 | 0.006 | 0.003 | 70.99 | 350.8 |
| 2032 | 21.76 | 6.87 | 0.28 | 0.034 | 0.014 | 73.80 | 315.6 |
| 2033 | 22.34 | 6.71 | 0.63 | 0.076 | 0.032 | 73.03 | 278.9 |
| 2034 | 22.31 | 6.59 | 0.54 | 0.065 | 0.027 | 70.59 | 311.9 |
| 2035 | 23.28 | 6.41 | 1.15 | 0.138 | 0.057 | 71.26 | 260.6 |
| 2036 | 24.24 | 5.88 | 1.86 | 0.224 | 0.093 | 70.39 | 252.8 |
| 2037 | 25.93 | 4.78 | 3.27 | 0.392 | 0.163 | 69.59 | 245.2 |
| 2038 | 27.11 | 4.07 | 4.20 | 0.504 | 0.210 | 68.80 | 243.1 |
| 2039 | 27.94 | 3.62 | 4.81 | 0.577 | 0.240 | 68.02 | 239.4 |
| 2040 | 28.54 | 3.33 | 5.20 | 0.624 | 0.260 | 67.25 | 237.0 |
| 2041 | 29.06 | 3.11 | 5.52 | 0.663 | 0.276 | 66.52 | 233.5 |
| 2042 | 29.47 | 2.95 | 5.76 | 0.691 | 0.288 | 65.79 | 232.9 |
| 2043 | 29.80 | 2.85 | 5.92 | 0.710 | 0.296 | 65.09 | 233.2 |
| 2044 | 29.76 | 2.68 | 5.78 | 0.693 | 0.289 | 63.20 | 414.7 |
| 2045 | 30.39 | 2.69 | 6.20 | 0.743 | 0.310 | 63.78 | 235.6 |
| 2046 | 30.59 | 2.66 | 6.26 | 0.751 | 0.313 | 63.16 | 238.1 |
| 2047 | 30.75 | 2.66 | 6.30 | 0.756 | 0.315 | 62.58 | 241.9 |
| 2048 | 30.90 | 2.66 | 6.32 | 0.758 | 0.316 | 62.01 | 247.1 |
| 2049 | 31.03 | 2.68 | 6.33 | 0.760 | 0.317 | 61.48 | 253.8 |
| 2050 | 31.16 | 2.69 | 6.35 | 0.762 | 0.317 | 60.96 | 261.5 |

<!-- end bills -->

## When the plan falls short

The combined plan repays $150bn in equipment credit by 2039 and pays $33.05bn interest. Before January 2032 receipts arrive, the margin after priority bills is only $0.78bn. The standby offer increases that minimum to $3.33bn, draws $178.18bn and costs $39.18bn interest. Higher borrowing is an option with a price.

If factories take four years to open, the proposed schedule misses 12 basic payments. Delaying supplementary care and removing fallback imports for displaced orders funds every payment. The [clothing test](iraq-basic-orders.md) still fails in 32 months and the opening FX margin falls below zero. Staging investment restores a positive margin but leaves 27 months of inadequate clothing provision. Normal household imports and ordinary care continue. Ending oil exports in 2031 still causes missed provision under the proposed terms.

The [26 cases](data/iraq-service-equipment.csv) use the [same monthly checks](iraq-sustainability.md) as the earlier financing review. **Cleared** requires the basket, obligations, bridge repayment and opening FX test to pass. **Exposed** means import commitments may require receipts later in the month. **Missed** means a household group lacks its current entitlement at least once. Years below prior care counts annual care shares below the physical reference at unrounded precision. A difference can be very small.

<!-- begin choices -->

| Plan | Basket misses | FX margin $bn | 2050 care % | Years below prior care | Paid h/adult in 2050 | Service FX 2027–50 $bn | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Physical provision | 0 | 0.81 | 59.71 | 0 | 261.1 | 157.41 | Cleared |
| Routine automation only | 0 | 0.78 | 60.96 | 0 | 260.6 | 163.59 | Cleared |
| Iraqi suppliers only | 0 | 0.81 | 59.71 | 16 | 261.7 | 91.73 | Cleared |
| Both changes | 0 | 0.78 | 60.96 | 0 | 261.5 | 94.94 | Cleared |
| 25% of routine savings as time off | 0 | 0.78 | 60.66 | 0 | 260.7 | 94.61 | Cleared |
| 50% of routine savings as time off | 0 | 0.79 | 60.35 | 0 | 259.8 | 94.26 | Cleared |
| 75% of routine savings as time off | 0 | 0.79 | 60.05 | 0 | 258.9 | 93.94 | Cleared |
| 100% of routine savings as time off | 0 | 0.79 | 59.76 | 0 | 258.1 | 93.62 | Cleared |
| 99% released hours available | 0 | 0.79 | 60.39 | 2 | 259.9 | 94.28 | Cleared |
| 98% released hours available | 0 | 0.79 | 59.81 | 4 | 258.3 | 93.63 | Cleared |
| 97% released hours available | 0 | 0.80 | 59.24 | 23 | 256.7 | 92.97 | Cleared |
| 75% released hours available | 0 | 0.84 | 46.61 | 23 | 221.1 | 78.36 | Cleared |
| 50% released hours available | 0 | 1.18 | 32.26 | 23 | 180.6 | 62.44 | Cleared |
| 25% released hours available | 0 | 3.02 | 17.90 | 23 | 140.0 | 46.60 | Cleared |
| 0% released hours available | 0 | 3.24 | 1.97 | 23 | 99.9 | 20.96 | Cleared |
| No volunteering | 0 | 0.57 | 52.24 | 24 | 261.7 | 81.90 | Cleared |
| Slow automation | 0 | -1.87 | 49.87 | 23 | 378.5 | 66.79 | Exposed |
| Chip disruption | 0 | 0.79 | 59.99 | 11 | 301.1 | 88.04 | Cleared |
| No local designs | 0 | 0.78 | 60.04 | 0 | 413.7 | 160.42 | Cleared |
| Higher imported content | 0 | -0.12 | 60.97 | 0 | 247.3 | 106.25 | Exposed |
| No equipment credit | 9 | -1.29 | 60.96 | 1 | 247.1 | 100.45 | Missed |
| Invoice standby | 0 | 3.33 | 60.96 | 0 | 262.7 | 94.86 | Cleared |
| Four years to open | 12 | -1.60 | 60.96 | 3 | 245.8 | 99.50 | Missed |
| Delay with staged care and imports | 32 | -0.03 | 60.96 | 9 | 255.9 | 91.07 | Missed |
| Delay with staged care, imports and investment | 27 | 25.63 | 60.97 | 7 | 234.6 | 91.45 | Missed |
| Oil exports end in 2031 | 16 | -2.67 | 60.17 | 14 | 198.7 | 93.09 | Missed |

<!-- end choices -->

## Reproduce the comparison

```sh
python3 -B national --economy --protect-basics --out /tmp/iraq-equipped
python3 -B national --economy --terms docs/data/iraq-service-time-off.json
python3 -B scripts/service_equipment.py --check
(cd national && python3 -B -m unittest test_service_equipment)
```

Use an unused directory for the first command. It starts with the [combined terms](data/iraq-service-equipment-terms.json) and tests alternatives if needed. The second command replays the shorter-shift choice unchanged. The [scenario file](data/iraq-service-equipment-cases.json) contains the inputs behind each row. The ordinary national reader still opens on Basket first. Select **Iraqi service equipment** for this plan.

## What would justify scaling up?

Start with the three care routines and compare them with ordinary teams serving similar caseloads. For meal rounds, record on-time deliveries, missed households, staff minutes and food waste. For repairs, record safe returns, repeat faults and parts waiting times. For referrals, count completed appointments and unresolved requests. Track voluntary participation, actual paid hours, unplanned overtime and time returned. Compare the delivered cost of Iraqi and imported equipment including power, repairs and replacement parts.

Publish these results by district alongside unmet demand. Use verified service quality, measured time and actual supplier invoices to revise the [assumed equipment mappings](../national/iraq/life/service_tools.py) before expanding. National averages cannot demonstrate that care reaches those who need it most.
