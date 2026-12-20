# Iraqi equipment for essential services

**What happens when a care team gets a better tool?** In the national simulation, meal rounds use packing and routing equipment, workshops test mobility aids, and referral teams match requests to available services. If the equipment works, the team can fulfil more requests or take shorter shifts. A purchase alone earns no time off and counts as no care.

[National comparison](../NATIONAL_RECORD.md#can-iraqi-service-equipment-give-people-more-time) · [Annual budgets](data/iraq-service-equipment-years.csv) · [Monthly accounts](data/iraq-service-equipment-months.csv) · [All 2,256 orders](data/iraq-service-equipment-orders.csv) · [Staffing choices by year](data/iraq-service-shifts.csv)

This study isolates the effect of service equipment. The [managed handover](../national/HANDOVER.md) also pays for new staff and plans utility capacity. Its care results use a different population and financing schedule.

## What improved and what remains open?

All four modelled household groups receive the basic entitlement in all 288 months of the combined plan. The model still cannot establish joint access to essential services at each address. In 2050 the plan delivers 60.96% of estimated care, up from 59.71% in [Physical provision](iraq-provision.md). About **6.59 billion equivalent care hours** remain unmet. Staff availability is the main constraint on supplementary care in 285 of the 288 months.

Domestic production makes the biggest difference to foreign purchasing. On the 94 named service contracts, FX spending falls from $155.66bn to $92.44bn over the full period. With routine automation alone it rises to $161.82bn. An imported tool can solve a staffing problem and make the foreign cash problem worse.

Average paid work across the economy rises from 261.7 to 262.0 hours per adult in 2050 in the combined case. Time saved on one task can support additional output elsewhere. These are national averages, not hours worked by an individual carer.

### How shorter shifts work

The service team chooses how much of the newly saved routine time on **additional paid care** to take back. The default uses available hours to meet outstanding demand. A separate [half-time-off scenario](data/iraq-service-time-off.json) allocates half of those savings to shorter shifts. It returns **88.73 million hours in 2050**, delivers 60.35% of care need and records 260.3 paid hours per adult. All three numbers describe the same simulation. The 88.73 million is the direct rota change, while paid hours per adult also reflect changes elsewhere in the economy.

For example, if a group of paid orders requires 90 hours after equipment saves ten and staff choose half the saving as leave, it needs 95 available hours. If power or materials permit only half the work, the team works 45 hours and takes 2.5 hours back. No new salary or income condition is posted. The ordinary service allocation and entitlement stay in place.

A fixed 98% staffing offer lowers care relative to the physical plan in four early years. Tying shorter shifts to realised savings avoids that loss in every year of the tested alternatives. Results remain sensitive to the share of released public hours that people are willing and qualified to offer in the first place. At 50% availability the combined plan delivers only 32.26% of estimated care in 2050.

## What service teams buy

The table shows the 12 routines tested with specialist support in 2050. The remaining FX column includes the contract’s consumables, imported equipment and foreign inputs in Iraqi awards. The [full register](data/iraq-service-equipment-orders.csv) covers all 94 annual service lines, including those with no additional automation.

<!-- begin routines -->

| Service | Equipment | Additional routine hours, millions | Iraqi award $m | Remaining FX $m |
| --- | ---: | ---: | ---: | ---: |
| Mobility aid repairs | Mobility aid fixtures and test benches | 26.518 | 837.96 | 400.92 |
| Neighbour meal rounds | Meal packing and route dispatch | 99.099 | 733.25 | 669.49 |
| Care service navigation | Accessible booking and referral tools | 59.232 | 948.85 | 291.34 |
| Accessible lesson editions | Captioning and transcription tools | 0.155 | 22.83 | 6.85 |
| Date grading workshops | Inspection and grading equipment | 0.106 | 13.08 | 5.39 |
| Grower order matching | Order matching and routing tools | 0.197 | 22.72 | 6.96 |
| Accessible recycling rounds | Collection routing equipment | 0.048 | 14.00 | 4.89 |
| Workshop energy review | Meter readers and diagnostic tools | 0.113 | 16.30 | 4.94 |
| Historical connection reservations | Trip scheduling tools | 0.101 | 23.66 | 7.12 |
| Family archive sessions | Archive scanners and indexing tools | 0.208 | 17.60 | 5.48 |
| Reviewed form translation | Translation and review tools | 0.122 | 22.80 | 6.85 |
| Community notice boards | Multilingual publishing tools | 0.249 | 12.65 | 4.70 |

<!-- end routines -->

The [activity catalogue](../national/society/activities.csv) sets the routine share of a service. The [task engine](../national/engine/technology/tasks.py) measures time saved after errors, downtime and review. The service uses the better of the ordinary and relevant specialist rates on eligible paid work. Routine time transferred from a voluntary role to paid cover can also qualify, once. The model preserves existing contact and supervision assumptions for home visits, respite, play and peer support. The new equipment never turns an unfilled volunteer shift into delivered care.

Service providers rent equipment by use at the existing simulated price of $1 per machine hour, with 0.25 kWh per hour in addition to ordinary power. Those rentals are separate from purchases of capital equipment. The installed national fleet indicates demonstrated capability. It does not supply an unlimited stock of free devices. Each order must have spending authority, staff, power, water, materials and FX. The model still assumes imported rentals are available when funded.

## Annual budgets

In 2050 the 94 contracts cost $26.66bn at constant 2024 prices. The local share is 31.16 trillion IQD and foreign spending is $2.69bn. The following steps reconcile the bill.

1. Start with $7.15bn in replaceable equipment purchases, comprising 60% of capital rentals and the full automation fee. The rest of the capital rental is already domestic.
2. Match each contract to a production capability. The opening Iraqi-managed share of that task’s installed equipment determines eligibility. New orders cannot qualify themselves. This is a proxy for know-how. Actual suppliers would need product tests and customer acceptance.
3. Share available tooling and staffed plant with other national orders. Iraq supplies $6.35bn of the eligible invoice. At the existing sourcing assumptions, 12% pays for imported raw inputs and 5% for advanced parts. The remaining $5.27bn is domestic value.
4. Combine approximately $761m of imported raw materials, $317m of advanced parts, $806m of imported finished equipment and $807m of service consumables. The original gross offer stays in the opening FX test. A local award releases FX at settlement. It cannot retrospectively fund an earlier transaction.

The $5.27bn saving compares the **same delivered orders** with imported equipment. The difference between the two national service plans is $4.95bn in 2050 because volumes, staffing and other bills also change. Total national imports across all sectors fall by about $1.41bn in that year. The figures measure different things and cannot be added together.

All programme amounts below are subsets of the existing public account. Local IQD uses the model conversion of 1,300 IQD per USD. It records invoice value and does not automatically create new currency. Raw and parts columns refer to the Iraqi equipment awards, which first appear in 2031.

<!-- begin bills -->

| Year | Local IQD tn | Service FX $bn | Iraqi awards $bn | Raw FX $bn | Parts FX $bn | Care % | Paid h/adult |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 13.79 | 1.74 | 0 | 0 | 0 | 15.71 | 492.4 |
| 2028 | 14.86 | 2.34 | 0 | 0 | 0 | 23.78 | 464.8 |
| 2029 | 15.08 | 2.38 | 0 | 0 | 0 | 23.64 | 451.5 |
| 2030 | 17.81 | 4.22 | 0 | 0 | 0 | 46.34 | 380.9 |
| 2031 | 20.48 | 6.07 | 0.08 | 0.010 | 0.004 | 66.63 | 365.6 |
| 2032 | 21.79 | 6.80 | 0.31 | 0.038 | 0.016 | 73.63 | 320.8 |
| 2033 | 22.39 | 6.68 | 0.68 | 0.081 | 0.034 | 73.05 | 279.9 |
| 2034 | 22.72 | 6.52 | 0.88 | 0.106 | 0.044 | 71.51 | 268.7 |
| 2035 | 23.42 | 6.31 | 1.28 | 0.153 | 0.064 | 71.27 | 260.5 |
| 2036 | 24.17 | 5.93 | 1.80 | 0.216 | 0.090 | 70.39 | 252.7 |
| 2037 | 25.92 | 4.80 | 3.25 | 0.390 | 0.163 | 69.60 | 244.9 |
| 2038 | 27.18 | 4.02 | 4.26 | 0.511 | 0.213 | 68.81 | 242.8 |
| 2039 | 27.99 | 3.58 | 4.86 | 0.583 | 0.243 | 68.03 | 239.2 |
| 2040 | 28.65 | 3.25 | 5.30 | 0.636 | 0.265 | 67.27 | 235.9 |
| 2041 | 29.09 | 3.08 | 5.56 | 0.667 | 0.278 | 66.52 | 234.0 |
| 2042 | 29.46 | 2.96 | 5.75 | 0.690 | 0.288 | 65.79 | 233.2 |
| 2043 | 29.75 | 2.89 | 5.87 | 0.705 | 0.294 | 65.09 | 233.8 |
| 2044 | 30.06 | 2.80 | 6.02 | 0.722 | 0.301 | 64.41 | 235.5 |
| 2045 | 30.34 | 2.72 | 6.15 | 0.738 | 0.308 | 63.76 | 241.6 |
| 2046 | 30.57 | 2.67 | 6.25 | 0.750 | 0.312 | 63.16 | 239.0 |
| 2047 | 30.75 | 2.66 | 6.29 | 0.755 | 0.315 | 62.58 | 242.4 |
| 2048 | 30.90 | 2.66 | 6.32 | 0.758 | 0.316 | 62.01 | 247.5 |
| 2049 | 31.03 | 2.68 | 6.33 | 0.760 | 0.317 | 61.48 | 254.3 |
| 2050 | 31.16 | 2.69 | 6.35 | 0.761 | 0.317 | 60.96 | 262.0 |

<!-- end bills -->

## When the plan falls short

The combined plan repays $150bn in equipment credit by 2039 and pays $33.01bn interest. Before November 2031 receipts arrive, the margin after priority bills is only $0.58bn. The standby offer increases that minimum to $2.27bn, draws $176.61bn and costs $38.82bn interest. Higher borrowing is an option with a price.

If factories take four years to open, the proposed schedule misses 12 basic payments. Delaying supplementary care and removing fallback imports for displaced orders funds every payment. The [clothing test](iraq-basic-orders.md) still fails in 32 months despite a positive minimum opening FX margin of $3.54bn. Staging investment still leaves 27 months of inadequate clothing provision. Normal household imports and ordinary care continue. Ending oil exports in 2031 still causes missed provision under the proposed terms.

The [26 cases](data/iraq-service-equipment.csv) use the [same monthly checks](iraq-sustainability.md) as the earlier financing review. **Cleared** requires the basket, obligations, bridge repayment and opening FX test to pass. **Exposed** means import commitments may require receipts later in the month. **Missed** means a household group lacks its current entitlement at least once. Years below prior care counts annual care shares below the physical reference at unrounded precision. A difference can be very small.

<!-- begin choices -->

| Plan | Basket misses | FX margin $bn | 2050 care % | Years below prior care | Paid h/adult in 2050 | Service FX 2027–50 $bn | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Physical provision | 0 | 0.39 | 59.71 | 0 | 261.7 | 155.66 | Cleared |
| Routine automation only | 0 | 0.58 | 60.96 | 0 | 261.7 | 161.82 | Cleared |
| Iraqi suppliers only | 0 | 0.39 | 59.71 | 12 | 262.1 | 89.30 | Cleared |
| Both changes | 0 | 0.58 | 60.96 | 0 | 262.0 | 92.44 | Cleared |
| 25% of routine savings as time off | 0 | 0.54 | 60.65 | 0 | 261.1 | 92.11 | Cleared |
| 50% of routine savings as time off | 0 | 0.50 | 60.35 | 0 | 260.3 | 91.80 | Cleared |
| 75% of routine savings as time off | 0 | 0.46 | 60.05 | 0 | 259.4 | 91.45 | Cleared |
| 100% of routine savings as time off | 0 | 0.41 | 59.76 | 0 | 258.6 | 91.14 | Cleared |
| 99% released hours available | 0 | 0.46 | 60.39 | 2 | 260.4 | 91.81 | Cleared |
| 98% released hours available | 0 | 0.34 | 59.81 | 4 | 258.8 | 91.17 | Cleared |
| 97% released hours available | 0 | 0.44 | 59.24 | 23 | 257.2 | 90.54 | Cleared |
| 75% released hours available | 0 | 0.92 | 46.61 | 23 | 221.5 | 76.45 | Cleared |
| 50% released hours available | 0 | 2.90 | 32.26 | 23 | 180.9 | 60.38 | Cleared |
| 25% released hours available | 0 | 3.36 | 17.90 | 23 | 140.2 | 44.25 | Cleared |
| 0% released hours available | 0 | 3.19 | 1.97 | 23 | 99.4 | 18.28 | Cleared |
| No volunteering | 0 | 0.67 | 52.24 | 24 | 262.2 | 79.52 | Cleared |
| Slow automation | 0 | -0.32 | 50.19 | 23 | 414.6 | 63.73 | Exposed |
| Chip disruption | 0 | 0.55 | 59.87 | 12 | 414.5 | 84.92 | Cleared |
| No local designs | 0 | 0.59 | 60.04 | 0 | 413.7 | 158.27 | Cleared |
| Higher imported content | 0 | -0.12 | 60.96 | 0 | 250.4 | 103.47 | Exposed |
| No equipment credit | 9 | -1.26 | 60.96 | 1 | 248.4 | 99.19 | Missed |
| Invoice standby | 0 | 2.27 | 60.96 | 0 | 263.0 | 92.56 | Cleared |
| Four years to open | 12 | -1.27 | 60.96 | 2 | 246.7 | 97.32 | Missed |
| Delay with staged care and imports | 32 | 3.54 | 60.96 | 4 | 260.6 | 95.73 | Missed |
| Delay with staged care, imports and investment | 27 | 32.13 | 60.97 | 4 | 235.3 | 93.77 | Missed |
| Oil exports end in 2031 | 15 | -2.68 | 60.18 | 13 | 198.9 | 90.93 | Missed |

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
