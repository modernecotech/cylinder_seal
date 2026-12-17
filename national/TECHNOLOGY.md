# What changes when Iraq builds its own AI systems and robots?

[National model](README.md) · [Worker handover](HANDOVER.md) · [Annual technology accounts](../docs/data/iraq-technology-transition.csv) · [Scenario comparison](../docs/data/iraq-technology-cases.csv) · [Inputs](../docs/data/iraq-technology-terms.json)

**The strongest reason to build local capability is the ability to keep equipment running and adapt it to Iraqi needs.** Assembly alone roughly halves the foreign bill for the systems in this exercise. It barely changes paid work or household purchases. The larger gains depend on engineering ability that Iraq would have to demonstrate.

All 28 paths start with the whole population of Iraq. Each uses the [handover's population, worker insurance, care, energy and household accounts](HANDOVER.md), covering 18 areas and up to 288 months from January 2027. The comparisons are conditional scenarios. The model has no verified national inventory of machines, linked roster of available technicians, audited supplier quotations or verified book of future export customers. The public run contains no private payroll register. It cannot certify a person's entitlement or prove local access.

## What the results mean for a family

- **Shared provision.** The staged management case supplies the basic order from January 2027, including to people who never earn wages. In December 2050 the common order is 247,851 IQD per person. The separate dividend of 431,435 IQD comes from available producer surplus after prior claims. The model creates no digital IQD simply because a machine is installed or a work hour disappears. The $58,800 in annual purchases includes wages, additional orders and wallet spending.
- **Care and access.** Within the model, care meets 17.9% of estimated need in 2027 and 68.9% in 2035. The combined national supply test holds continuously from January 2039. It checks the basic order, minimum goods, housing, essential power, water, care hours and service bills. The [local evidence test](FIELDWORK.md) still needs delivery, quality and waiting-time records.
- **Time gained.** The December 2050 saving of 94.2% uses a much larger hypothetical workload at conventional productivity as its denominator. Actual paid work rises from 9.74 million full-time equivalents (FTE) in January 2027 to 15.63 million in December 2050, including 4.72 million additional care FTE. Annual work per resident rises from 324 hours to 348. The conditional human development index reaches 0.849. These figures cannot establish that a particular person has more free time.
- **Choice of hours.** Offering half the private work hours from 2035 still covers all monthly basic orders. Continuous wider provision moves to February 2042 and annual purchases fall to $34,312. With wider automation of service routines under the same hours offer, paid FTE fall from 13.40 million to 12.06 million and purchases reach $34,271. Participation in public care shifts is a separate assumption.

![Annual paid hours per resident including children and people outside paid work](../docs/images/iraq-technology-work.svg)

## Where does the machinery come from?

The [machine-building extension](MACHINE_TOOLS.md) follows the next step from imported equipment to production of precision tools using earlier Iraqi machinery. It keeps the staged technology offers and adds operating records, procurement and retirement for six named machinery lines. Its [annual accounts](../docs/data/iraq-machine-annual.csv) report AI and robotics invoices alongside each year's machine investment. Those results depend on a different supplier policy and have their own comparison cases.

## What should Iraq try to make?

The proposed sequence below describes procurement priorities. The budgets further down are totals for functional tasks. No facility, contract or licence in this sequence is presumed to exist.

| Period | Iraqi production and operation to develop | Import exposure and evidence for the next order |
| --- | --- | --- |
| 2027–2030 | Equip shared compute rooms, repair benches and metrology labs. Build racks, cabinets, fixtures, conveyors and enclosures. Test Arabic and Kurdish document handling, agricultural grading and machine inspection against manual work. | Source accelerators, instruments, specialist drives and sensors as needed. Record delivered units, peak load, cooling water, maintenance time, rejected work and human review on each site. |
| 2031–2035 | Develop locally serviceable irrigation controls, date sorting and packaging lines, mobility aids, motor controls and warehouse handling. Train technicians to repair and recommission them. | Qualify substitute parts with independent test results. Require the ability to restore operation without overseas vendor access before counting local control. |
| 2036–2040 | Reuse proven tooling across food, workshops, construction and services. Maintain local models, control software, spares catalogues and deployment tools. | Rebid imported and domestic alternatives on cost per accepted job, lifecycle FX, reliability and safety. Record domestic value added separately from final assembly. |
| 2041–2050 | Redesign machinery and software for additional tasks. Offer repair, integration and engineering services to overseas buyers where a customer pays. | Use demonstrated deployments and collections to revise the next order. Keep advanced parts available from international suppliers where local manufacture has yet to qualify. |

Before a firm commissions equipment it should record the affected work, give notice, offer paid learning or transfer and fund protected losses. [Worker transition accounts](HANDOVER.md) carry these obligations separately from common provision. A cost overrun, a failed quality check or a shortage should prompt an examination of the failing task, supply chain, staffing and financing before the next tender. Safety-critical decisions and face-to-face care require separate validation.

## How quickly might capability change?

There is evidence for testing different speeds. The [Stanford 2025 AI Index](https://hai.stanford.edu/ai-index/2025-ai-index-report/research-and-development) reports that querying models at comparable MMLU performance fell from $20 to $0.07 per million tokens between November 2022 and October 2024. That measure excludes most of the cost of installing and supporting a system. The [2026 AI Index](https://hai.stanford.edu/assets/files/ai_index_report_2026.pdf#page=69) describes continued agent failures and difficulties for robots in less structured settings. The [ILO's 2025 task analysis](https://www.ilo.org/sites/default/files/2025-05/Research%20brief_GenAI%202025%20Update.pdf#page=1) distinguishes task exposure from the disappearance of occupations.

Local capability can also change. The [International Federation of Robotics](https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally) reports 354,226 industrial robot installations in China in 2025 and a domestic supplier share of 55%. Supplier nationality alone tells us little about imported components or operating rights. No Chinese share or AI price decline is applied to Iraq.

The staged run interpolates the [existing engineering profiles](engine/technology/tasks.json) separately for the seven information tasks and five physical tasks. Dates and coefficients below are hypotheses. The other runs test unchanged opening offers, faster improvement and each family advancing alone.

| Offer | AI | Robotics | Share of equipment gap tendered | Capital cost factor | Energy factor | Error, review and downtime factor |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Modest | 2027 | 2027 | 16% | 1.00 | 1.00 | 1.00 |
| Extensive | 2031 | 2035 | 42% | 0.52 | 0.55 | 0.42 |
| Advanced (`near`) | 2038 | 2047 | 100% | 0.23 | 0.16 | 0.05 |

Task-specific technical potential also changes. The tender covers a share of the gap between the desired and surviving fleet. The model opens tenders immediately because the dated profiles already phase in adoption. Retaining the older eight-year tender ramp as well causes missed basic orders in all 12 months of 2028. The [original handover](HANDOVER.md) keeps its own advanced opening specification and tender ramp.

An accepted, funded order first works the following year. Each installation keeps its original engineering characteristics for its six to nine years of service. Running costs reflect the installed mix, including more expensive substitute hardware. The [task engine](engine/technology/task_workload.py) charges installation, support, maintenance, power, water and review. Available crews, payments, construction, component deliveries and the grid determine what runs. A better new bid never upgrades the whole installed fleet overnight.

## What changes when production moves to Iraq?

The [procurement code](iraq/life/local_technology.py) uses the existing builder invoices. Annual system purchases include local installation even for imported equipment. Each system's foreign content enters the national accounts once.

| Case | Treatment of the equipment and the rights to operate it |
| --- | --- |
| Imported AI and robots | Reserve a foreign order from the opening equipment bid within the builders' monthly machinery pool. Preserve other local machinery contracts. Final awards require paid finished imports. |
| Iraqi assembly | Attribute the same fraction of purchases to Iraqi production as the machinery pool supplies locally. Keep 12% raw inputs and 5% advanced parts imported on those invoices. Assembly earns no independent operating rights. |
| Iraqi management | Qualify a subset of assembled systems for local operation, repair and adaptation. Qualification needs general machinery awards and prior design investment. The remainder operates on the same terms as assembly. |
| All machine bids imported | Remove domestic general and dedicated machinery awards across the builders' pool. This much broader stress can reduce investment and output enough to shrink the system bill. |

**Learning.** A quarter of local technology partnership spending builds design capability. Each unit of qualified work requires 0.2 units of accumulated design value and 20% of the design stock expires annually. Independently supported systems start with 25% extra technical support time. On that portion only, support hours per unit fall by 10% for every doubling of `1 + prior qualified orders / first nonzero annual task workload`, measured in equivalent hours for the same task. Turning this learning off raises paid work from 15.63 to 15.68 million FTE. These parameters require measurements from Iraqi plants.

**Adaptation.** The inherited rule starts with 90% of conventional work eligible for automation. It adds the remaining share multiplied by the fraction of installed task capacity under local management and the chosen adaptation factor. In 2050, local control of 88.6% of capacity brings eligibility to 98.86% with full adaptation. This applies a common gain across sectors. Actual performance on each task still matters. The 2050 annual purchases per resident are $39,701 with no added scope, $51,190 at half the gain and $58,800 at the full gain. Treat the magnitude as unverified until measured job by job.

**Supply continuity.** The [chip stress](adaptive/worlds.json) reduces robot prices in 2031, removes standard new chips in 2036 and leaves 5% software access and 75% parts availability. The task catalogue already allows offline use and partial substitution. Controlled systems can run their own software and remain exposed to imported parts. Under this shock, even with unchanged task scope, managed systems sustain $27,404 in 2050 annual purchases per resident compared with $14,461 under assembly. The broader trade disruption still leaves 19 missed basic months.

**Service work.** The two routine variants allow equipment to take on half or all of the remaining technical scope in [12 listed routines](iraq/life/service_tools.py), subject to actual equipment performance, charges and staffing. The care routines cover meal logistics, mobility aids and referrals. No extra automation is credited to personal visits or supervision. Extending half the remaining scope cuts additional care work from 4.72 to 3.40 million FTE in 2050. With no new care shifts, the share of need met rises from 52.5% to 60.0%. The shortfall remains substantial.

## National outcomes

System FX adds purchases and upkeep over 2027–2050. Paid FTE, extra care FTE and the common dividend per person are December 2050 values. Care is included in total FTE. Purchases are annual per person in constant 2024 dollars. Basic gaps and FX exposure count months across the run. Continuous provision starts with the first month after the final wider supply failure. A stopped run has no 2050 result.

An exposed month means opening FX would be insufficient if protected inputs, contracted service requests and scheduled industrial debt service all came due before current receipts. Actual settlement allows receipts in the same month. A zero in the basic column therefore leaves a separate timing question.

<!-- begin technology-paths -->

| Technology case | System FX, $bn | Paid FTE, m | Extra care FTE, m | Purchases each, $ | Dividend IQD | Basic gaps, months | FX timing, months | Continuous provision from |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Iraqi management | 39.0 | 15.63 | 4.72 | 58,800 | 431,435 | 0 | 8 | 2039-01 |
| Imported AI and robots | 83.3 | 17.96 | 4.86 | 39,761 | 352,571 | 0 | 8 | 2039-01 |
| Iraqi assembly | 40.3 | 17.96 | 4.86 | 39,755 | 352,696 | 0 | 8 | 2039-01 |
| Managed, unchanged task scope | 28.9 | 17.96 | 4.86 | 39,701 | 354,111 | 0 | 8 | 2039-01 |
| Managed, half the scope gain | 33.9 | 17.89 | 4.79 | 51,190 | 407,249 | 0 | 8 | 2039-01 |
| Managed, no support learning | 39.0 | 15.68 | 4.72 | 58,792 | 432,534 | 0 | 8 | 2039-01 |
| Managed, eight-year tenders | 35.9 | 15.44 | 4.72 | 55,277 | 413,607 | 12 | 11 | 2050-02 |
| Opening technology held fixed | 6.9 | 19.90 | 6.78 | 10,578 | 138,752 | 12 | 29 | Never |
| AI advances alone | 9.4 | 18.21 | 5.10 | 14,317 | 174,890 | 0 | 20 | 2043-02 |
| Robotics advances alone | 21.2 | 19.56 | 6.46 | 20,418 | 223,571 | 0 | 18 | 2048-04 |
| Faster AI and robotics | 40.1 | 13.16 | 4.70 | 68,533 | 557,309 | 0 | 0 | 2046-09 |
| Half of remaining routines | 38.5 | 14.23 | 3.40 | 58,202 | 419,254 | 0 | 8 | 2038-12 |
| All remaining routines | 37.8 | 12.78 | 2.06 | 57,511 | 402,679 | 0 | 8 | 2038-12 |
| No new care shifts | 37.9 | 10.79 | 0.00 | 59,588 | 390,781 | 0 | 0 | Never |
| More routines without new care shifts | 38.0 | 10.80 | 0.00 | 59,560 | 390,569 | 0 | 0 | Never |
| Half buyer pool | 35.4 | 14.96 | 4.72 | 55,114 | 388,863 | 0 | 8 | 2039-02 |
| No documented buyers | — | — | — | — | — | — | — | 2050-01 needs an additional USD 718.607m to cover protected production inputs |
| Imported systems, chip shock | 29.4 | 19.64 | 6.53 | 14,470 | 174,254 | 0 | 14 | 2050-09 |
| Assembly, chip shock | 16.7 | 19.64 | 6.53 | 14,461 | 174,305 | 0 | 14 | 2050-09 |
| Managed, chip shock | 17.6 | 18.01 | 4.91 | 33,841 | 363,509 | 0 | 9 | 2047-09 |
| Managed, chip shock and unchanged scope | 15.5 | 18.09 | 4.98 | 27,404 | 300,316 | 0 | 10 | 2047-09 |
| Managed, trade disruption | 43.7 | 16.63 | 4.99 | 15,032 | 136,039 | 19 | 41 | Never |
| All machine bids imported | 24.4 | 7.15 | 0.00 | 3,909 | 28,921 | 60 | 73 | Never |
| Half private hours offered from 2035 | 29.2 | 13.40 | 4.72 | 34,312 | 268,236 | 0 | 24 | 2042-02 |
| Half hours and more routine tools | 29.0 | 12.06 | 3.40 | 34,271 | 266,417 | 0 | 23 | 2042-02 |
| Borrow only at shortfall | 38.5 | 15.39 | 4.72 | 52,478 | 394,684 | 11 | 40 | 2039-12 |
| Twelve months of import cover | 39.0 | 15.63 | 4.72 | 58,794 | 431,341 | 0 | 5 | 2039-01 |
| Two years of import cover | 39.2 | 15.66 | 4.72 | 59,270 | 433,681 | 0 | 1 | 2050-02 |

<!-- end technology-paths -->

## Annual procurement and operation

The Iraqi management case below splits local outlays in trillion IQD from imported equipment and subsequent operation in millions of constant 2024 dollars. Parts are already in the two equipment FX columns. Upkeep combines the two families. The local values use the settlement conversion of 1,300 IQD per model dollar. They measure the domestic portion of invoices, including installation. They do not represent additional currency issuance. Managed capacity is weighted by installed task hours. Annual paid hours use the full resident population, including children. A care gap counts even if the reported annual percentage rounds to 100%.

In 2028 the model funds $12.87bn of prior grid stages and places no new task orders. Operating costs continue on equipment bought in 2027. In 2050 the two fleets require about 7,750 GWh of electricity. The detailed file includes grid completions, combined water demand, repairs, orders, retirements and work attempted by technology family.

<!-- begin technology-budgets -->

| Year | AI IQD tn | AI $m | Robots IQD tn | Robots $m | Of which parts $m | Upkeep IQD tn | Upkeep $m | Managed | Hours each | Care gaps, months |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 0.175 | 187.6 | 0.238 | 269.3 | 0.0 | 0.000 | 0.0 | 0.0% | 324 | 12 |
| 2028 | 0.000 | 0.0 | 0.000 | 0.0 | 0.0 | 0.038 | 25.1 | 0.0% | 332 | 12 |
| 2029 | 0.395 | 416.3 | 0.568 | 641.4 | 0.0 | 0.038 | 25.1 | 0.0% | 338 | 12 |
| 2030 | 0.484 | 496.8 | 0.802 | 892.2 | 1.4 | 0.131 | 83.3 | 0.0% | 343 | 12 |
| 2031 | 0.470 | 413.8 | 1.098 | 1,060.2 | 20.2 | 0.256 | 159.7 | 0.3% | 350 | 12 |
| 2032 | 0.514 | 197.2 | 1.709 | 702.0 | 129.8 | 0.407 | 240.1 | 3.0% | 333 | 12 |
| 2033 | 0.614 | 143.5 | 2.148 | 535.5 | 197.7 | 0.574 | 303.2 | 9.1% | 325 | 12 |
| 2034 | 0.458 | 111.1 | 2.366 | 616.0 | 199.7 | 0.750 | 352.6 | 15.9% | 352 | 12 |
| 2035 | 0.564 | 128.8 | 2.270 | 561.5 | 202.0 | 0.958 | 399.5 | 22.2% | 348 | 12 |
| 2036 | 0.732 | 138.2 | 2.198 | 453.6 | 217.3 | 1.140 | 411.2 | 31.5% | 343 | 12 |
| 2037 | 0.782 | 169.8 | 2.319 | 559.1 | 220.0 | 1.306 | 396.7 | 44.2% | 338 | 12 |
| 2038 | 1.006 | 138.4 | 3.986 | 615.0 | 390.4 | 1.478 | 389.2 | 53.9% | 359 | 10 |
| 2039 | 0.949 | 121.1 | 5.687 | 810.6 | 528.3 | 1.772 | 388.1 | 61.9% | 372 | 0 |
| 2040 | 0.921 | 115.1 | 6.911 | 960.9 | 626.8 | 2.120 | 410.3 | 66.5% | 383 | 0 |
| 2041 | 1.072 | 133.6 | 7.668 | 1,063.4 | 698.3 | 2.540 | 440.1 | 70.1% | 387 | 0 |
| 2042 | 1.340 | 167.8 | 8.412 | 1,170.5 | 776.1 | 3.036 | 448.4 | 75.6% | 385 | 0 |
| 2043 | 1.567 | 196.4 | 9.082 | 1,262.0 | 845.3 | 3.563 | 469.6 | 79.3% | 384 | 0 |
| 2044 | 1.922 | 240.7 | 9.477 | 1,312.1 | 901.6 | 4.120 | 500.2 | 82.3% | 386 | 0 |
| 2045 | 1.938 | 242.9 | 9.892 | 1,366.2 | 934.1 | 4.712 | 541.8 | 84.5% | 388 | 0 |
| 2046 | 2.003 | 254.0 | 10.466 | 1,457.2 | 980.9 | 5.319 | 587.4 | 86.3% | 386 | 0 |
| 2047 | 2.313 | 295.7 | 11.662 | 1,632.1 | 1,093.9 | 5.926 | 632.8 | 87.5% | 380 | 0 |
| 2048 | 2.785 | 359.4 | 12.033 | 1,700.4 | 1,155.6 | 6.526 | 678.2 | 88.1% | 367 | 0 |
| 2049 | 3.239 | 421.1 | 14.213 | 2,023.8 | 1,359.8 | 7.091 | 718.6 | 88.5% | 357 | 0 |
| 2050 | 3.818 | 498.1 | 16.361 | 2,337.1 | 1,571.0 | 7.743 | 777.9 | 88.6% | 348 | 0 |

<!-- end technology-budgets -->

## Reconcile the FX and credit accounts

The $83.35bn foreign cost of imported systems and $40.26bn for assembly include system maintenance. The wider builders' machinery **purchase** account moves from $2,516.75bn to $2,504.49bn, a $12.26bn difference. Other machinery competes for the same domestic production. In the full adaptation case, higher output and investment bring the broader figure to $3,363.85bn even though systems alone use $38.97bn. Adding either system bill to the national import total would count invoices twice.

Industrial credit pays for the eligible foreign portion of the wider construction programme. In the staged management case, the ten-month import cover assumption leads to $169.38bn of draws, the same principal repaid and $37.20bn of interest. Eight months have timing exposure. The largest deficit before receipts is $1.89bn in January 2033. Using twelve months of cover brings exposure down to five months, at $178.18bn drawn. Two years of cover leaves one month exposed and costs $45.64bn in interest. Borrowing only when funds run out leaves 11 months with basic gaps. The cover setting affects when the model draws credit against equipment invoices. It never locks away cash.

These loans and future sales are hypothetical. With only documented export orders admitted, the empty buyer book stops the run in January 2050 with a $718.607m shortfall for protected inputs. See the [calibration review](../docs/iraq-calibration.md) for the missing buyer evidence. The service equipment and grid accounts have their own charges outside the task systems subtotal.

## Reproduce or change the assumptions

From the repository root, use new output directories for individual runs.

```sh
python3 -B national --technology-transition --out technology-run
python3 -B national --economy --terms docs/data/iraq-technology-terms.json --out technology-replay
python3 -B scripts/technology_transition.py --check
(cd national && python3 -B -m unittest test_technology_transition)
```

Copy the [terms](../docs/data/iraq-technology-terms.json) to change the dated profiles, procurement, learning or routine scope in `policy.technology_progress`. The adaptation factor is `policy.local_technology.scope_gain`. [The generator](../scripts/technology_transition.py) defines the 28 cases and rebuilds the tables, chart and CSVs when run without `--check`. The [fleet audit](iraq/life/technology_progress.py) reconstructs surviving capacity and operating coefficients from earlier orders and checks local and foreign invoices against the national ledger.

The annual file has 648 rows across 27 completed paths. The cases file includes the failed path and its stopping reason. In a completed case the annual columns describe 2050. The draw, principal and interest columns prefixed with `total_`, cumulative FX, bridge and premium totals, exposure and shortfall counts cover the full period. In the annual file, `_m` monetary fields are millions of model dollars, `_bn` are billions, `_iqd_tn` are trillion IQD and `_h` are hours. Raw physical capacity is measured in conventional task hours per year. The model does not infer a robot count from hours.
