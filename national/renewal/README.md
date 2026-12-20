# Can Iraq afford to replace what it builds?

> **Earlier study · 2027–2051.** Follow equipment as it ages and see which operators can pay for replacements. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

[National study guide](../README.md) · The [maintenance study](../upkeep/) tests what happens when operators can pay separate crews for the upkeep missed here.

[Four-page decision brief](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/renewal/output/pdf/iraq-renewal.pdf) · [14,061 run records](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/renewal/data/runs.csv) · [Results by portfolio](data/summary.csv) · [Reproduce the study](#reproduce-the-study)

**Paying for the first replacement proved much easier than sustaining the programme.** Of 13,824 intervention cases under stress, 6,444 covered the first year of retirements. Only 449 replaced everything due through 2051. Of those, 223 also covered all annual deposits and passed the service and payment tests. Just 89 of those 223 increased job-years and lowered household bills relative to continuing existing work.

**None of the 223 kept up with all maintenance.** Every simulation, including Continuation, left some target household spending unfunded. The study supports testing smaller programmes with conditional renewal funding. It cannot establish national affordability.

These are deterministic simulations for Iraq, 2027–2051. The budget, thresholds and stress levels are assumptions. Counts describe coverage of the chosen combinations and have no probability interpretation. All money is undiscounted, in constant model USD. The [national methods](../METHODS.md) and [source register](../inputs/sources.json) distinguish observed inputs, estimated accounts and policy assumptions.

## Who pays for replacement?

The [previous study](../sweep/) found missing annual deposits in every intervention. Here we vary both the scale of the programme and the terms of its public contracts. The **same $1bn a year** comes from existing public investment. The full Baghdad railway and city account enters once in every run.

1. Cap public purchases, including any public replacement orders, plus training, overlap and income protection. Funds already saved by operators may also pay for replacements. Existing work keeps any unused allocation.
2. Pay ordinary service contracts first. These already help with operating costs and contributions towards renewal, subject to delivery, funding and the annual **$480m combined contract ceiling**.
3. In the two new variants, share remaining contract capacity in proportion to eligible operators' missing annual deposits. Each operator must deliver a positive service and operate at or above the chosen fraction of effective capacity after commissioning and deterioration. The supplement goes directly into the closing renewal fund. It cannot increase today's service, pay a dividend or finance an order already made.
4. Withhold supplements if instalments are delayed. Prior public arrears or an external funding gap block new contracts. Even with cash, replacement orders face the same approval, labour, credit, port, customer and resource limits as other investments. Renewals have priority over expansion.

The table counts **passes per 1,152 interventions** in each column at each cap, covering nine portfolios under 128 settings. [Full counts and medians](data/summary.csv) · [Oil and bank funding breakdown](data/funding.csv)

| Annual programme cap | Ordinary contracts | Supplement at 50% activity | Supplement at 75% activity | Of the 50% passes, more work and lower bills |
|---|---:|---:|---:|---:|
| $520m | 0 | 2 | 0 | 2 |
| $260m | 0 | 28 | 5 | 10 |
| $130m | 0 | 70 | 14 | 28 |
| $65m | 0 | 88 | 16 | 32 |

A smaller programme creates fewer renewal obligations and can also deliver less. Raising the eligibility threshold to 75% excludes some operators whose output is constrained by power or water. The **same 50% minimum** applies to the service test across all rules.

At the $130m cap, compare each 50% case with its ordinary counterpart. Missing deposits fell in all 1,152 pairs, by a median $250m. Unreplaced value fell in 186, rose in 184 and stayed unchanged in 782. Job-years fell in 1,026 pairs. Contract spending displaces existing work and affects what gets installed and eventually retires. Read the value due alongside the value unreplaced. [Paired effects](data/paired.csv)

## Where the money goes in 2033

In the **reference Maintenance case**, with a $130m cap and 50% eligibility, the operator opens 2033 with $409.5m saved. It pays $117m for its first replacements, deposits $136.5m and closes with $429m. That year, $130m of the public allocation goes to the programme, $120.63m to contracts **including** $30.44m in deposit support, and $749.37m to existing work. The operator still defers $10.96m of maintenance. [Annual records](data/reference.csv)

| Maintenance over 25 years, $m except job-years | Ordinary | 50% | 75% |
|---|---:|---:|---:|
| Total service contracts | 3,827.58 | 5,556.57 | 4,346.19 |
| Deposit support included above | 0 | 1,619.19 | 408.81 |
| Retirements left unreplaced | 39.57 | 0 | 0 |
| Missing annual deposits | 1,571.72 | 0 | 1,210.38 |
| Deferred maintenance | 565.82 | 582.91 | 582.91 |
| Bill relief after fees versus Continuation | 499.86 | 512.98 | 512.98 |
| Extra job-years versus Continuation | 290,814 | 274,117 | 299,535 |

The 50% rule covered $4.68bn of retirements from accumulated funds over 19 years with replacements due. Relative to ordinary contracts, it cut bills by an extra $13m and delivered about 16,700 fewer job-years. The 75% rule replaced everything due but left $1.21bn of annual deposit requirements uncovered. Missed deposits and expired assets can overlap. Adding them would overstate the shortfall.

## Who gains and who pays more?

In the separate reference setting, the 50% rule yielded zero, two, seven and nine passes as the annual cap fell from $520m to $65m. Neither of the other rules passed at any cap. The table shows all nine choices at $130m with 50% eligibility. Changes are relative to Continuation in that setting. Positive bill relief means households pay less after service charges. Negative imports mean fewer foreign purchases. Job-years sum annual changes in positions. [All 108 reference interventions](data/reference-summary.csv)

| Portfolio | Extra job-years | Bill relief $m | Imports change $m | Passed |
|---|---:|---:|---:|:---:|
| Maintenance | 274,117 | 513.0 | -1,451 | Yes |
| Cooling | 97,790 | 52.4 | -1,409 | No |
| Food & water | 262,323 | -626.4 | -1,060 | Yes |
| Enabling systems | 84,542 | -0.1 | -54 | Yes |
| Storage | 40,987 | 146.7 | 1,231 | Yes |
| People & culture | 207,676 | -0.3 | -1,588 | No |
| Local livelihoods | 224,844 | -573.0 | -1,085 | Yes |
| Trade and reuse | 142,919 | 182.0 | -273 | Yes |
| Mixed | 134,396 | -155.3 | -513 | Yes |

Food & water cut cumulative water demand by 5.93 billion cubic metres while raising household bills. Storage raised the mean share of electricity demand served by 0.37 percentage points at an additional $1.23bn in imports. Cooling and People & culture covered every retirement due but missed $33m and $67m in deposits respectively. The accounts omit some public value of conservation, care and outdoor comfort.

## What happens when conditions deteriorate?

All 223 stress passes occurred in 16 settings with reference oil sales and receipts, $1.8bn monthly bank funding and reference renewable water inflow. The other conditions still matter. Of the 223, 194 occurred with 18% grid losses and 29 with 32% losses.

Filter the [run records](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/renewal/data/runs.csv) to Maintenance, limit 130 and rule `half`. The three cases below share 18% grid losses, an annual programme import allowance of 4,500 tonnes through 2035, 18,000 technicians, reference capital costs and the higher bank inflow.

| Cell | Change from cell 786 | Peak year-end arrears | Missing deposits | Unreplaced | Extra job-years |
|---|---|---:|---:|---:|---:|
| 786 | None | $0 | $0 | $0 | 275,440 |
| 274 | Oil down 20% in 2030–34 | $42.10bn | $227m | $468m | 79,594 |
| 530 | Water inflow down 40% in 2030–40 | $0 | $0 | $702m | 178,461 |

In cell 530 the service access index fell below 0.50 in 2038. The existing continuity rule then held orders in 2039–41, despite $819m in the fund at the end of 2038. Each year $234m of equipment expired without replacement. The index reflects connections, water shortfalls, service payments, essential electricity and population growth. It differs from the activity threshold for deposit support.

A [separate diagnostic test](test_renewal.py) outside the grid lowered the access threshold to 0.47 and eliminated this replacement gap. Access still fell below 0.50. The size of this loss depends on how procurement responds to shortages. A useful policy test would allow essential repairs during a freeze only with verified staff, cash, materials and service protection.

## What would still have to be true?

- **Maintenance would need crews and usable resources.** Every passing stress case deferred at least $111m of upkeep over 25 years. A renewal fund alone cannot deliver a maintenance visit. Deferred upkeep measures the sum of annual missed work, which can differ from the cost of clearing the backlog.
- **Household accounts would need reconciliation.** Across all 14,061 runs, the peak annual gap after savings draws ranged from $29.74bn to $30.75bn. Informal income, transfers, survey coverage and savings are uncertain. The gap cannot establish actual household borrowing or deprivation.
- **Public finance would need to withstand disruption.** Under the oil shock, every intervention missed at least part of its first retirement. Authorisation alone cannot ensure that the government pays on time. Higher funding can also raise debt.

## Design and checks

The [design](design.json) takes 128 combinations from the [earlier grid](../sweep/design.json) and keeps their cell numbers. Oil sales and receipts vary between 80% and 100% in 2030–34, renewable water between 60% and 100% in 2030–40, and programme port capacity between 4,500 and 85,000 tonnes per year in 2027–35. For 2027–51, network losses are 18% or 32%, monthly bank inflow $1.1bn or $1.8bn, qualified workers 18,000 or 31,500 and capital costs 100% or 128%. Heat demand stays at reference, AI eligibility at 32% and the contract ceiling at 48% of the allowance.

Cell 0 is separate. It uses 25% losses, reference oil, water and costs, and the higher port, bank and labour settings. Each setting has one Continuation and 108 interventions (nine packages × four caps × three rules). Together they give 13,952 stress runs and 109 reference runs, or **351,525 simulated years and 4,218,300 monthly accounts**. The study includes 1,280 prior controls. Avoid counting those twice when combining studies.

The [analysis](analyse.py) checks the following conditions.

- `first_replaced` requires positive retirements and full replacement in the first year due. `all_replaced` checks all years. `fully_provided` also requires zero missing annual deposits.
- `service_floor` additionally requires zero operator cash gap, every component delivering in every year and a minimum 50% activity for installed operations. Activity measures the fraction of effective capacity in use. Total national grid reliability and the access index are separate measures.
- `paid` is the pass used here. It adds no missed public service payments, year-end arrears or external gaps. Financial tests allow $1 for rounding. `gains` adds positive job-years and bill relief. `upkeep_current` separately adds zero deferred maintenance to the pass.
- `national` uses the [national warning rules](../comparison.py), including household funding. No run cleared these rules. The [monthly balance checks](data/residuals.json) test arithmetic consistency. The [receipt](data/receipt.json) identifies inputs, code and outputs for repeatability. Neither establishes predictive accuracy.

## Reproduce the study

Run from `national/` with Python 3.13. Use a fresh directory for each new run. The model, tests and analysis use the standard library.

```sh
python3 -B -m unittest -q
python3 -B -m renewal.analyse renewal/data --check
python3 -B -m renewal.case /tmp/iraq-maintenance --cell 0 --package Maintenance --limit 130 --rule half
python3 -B -m renewal.case /tmp/iraq-drought --cell 530
python3 -B -m renewal.batch /tmp/iraq-renewals --workers 6
python3 -B -m renewal.analyse /tmp/iraq-renewals
diff renewal/data/receipt.json /tmp/iraq-renewals/receipt.json
```

The [case exporter](case.py) writes annual, monthly, firm, regional, household, retirement and transaction tables, plus annual Continuation and a settings file. Use any cap above zero up to $520m with `ordinary`, `half` or `three_quarters`. In the tables, `_m` on money columns denotes millions of USD, `_mm3` denotes millions of cubic metres and `_pp` denotes percentage points. Supplement amounts are included in contracts. The [batch runner](batch.py) records one row per run, plus every reference year. The checks compare all shared fields of the matched controls, recompute summaries and verify 2,725 annual reference records. CI also reruns selected matched cases.

To typeset this edition again, install ReportLab 4.5.1 and run `python3 -B -m renewal.brief /tmp/iraq-renewal.pdf`. Review the narrative against the data when changing the assumptions.
