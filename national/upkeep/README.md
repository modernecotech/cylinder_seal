# Who will maintain Iraq's new equipment?

> **Earlier study · 2027–2051.** Check how maintenance crews, spare parts and funding affect service reliability. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

[National study guide](../README.md) · The [combined programme study](../synergy/) reuses the staff reservation rule and both caps to test whether two portfolios can share resources.

[Four-page brief](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/upkeep/output/pdf/iraq-upkeep.pdf) · [All 16,383 runs](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/upkeep/data/runs.csv) · [Portfolio results](data/summary.csv) · [Reproduce the study](#reproduce-the-study)

**Reserving qualified staff helped more equipment stay in service. It also postponed construction.** Of 16,128 intervention cases under stress, 713 covered replacement, deposits and upkeep while meeting the operating and payment tests. Of those, 507 also met the thresholds for service access, wage protection and essential power. Only 168 added job-years, cut household bills and reduced the gap between target spending and available income together.

The 168 cases cover just **48 distinct combinations of portfolio, budget and setting**. Different rules can give the same result. Maintenance accounted for 78 cases, Trade and reuse for 58 and Cooling for 32. Their performance depends on the assumed cost of hiring crews, the services people pay for and whether public contracts can be honoured.

**No rule protected services across all the stresses.** All 507 protection passes occurred in the 16 settings with reference oil and water inflows and the higher bank funding assumption. Every case left some household expenditure unfunded. This limits any claim about national affordability.

These are deterministic simulations for 2027–2051. Counts measure coverage of this design. They carry no probability. Totals are undiscounted constant model USD. The [national methods](../METHODS.md) and [source register](../inputs/sources.json) describe the evidence and data gaps.

## What the public budget buys

The [renewal study](../renewal/) showed that every intervention deferred some upkeep. The model paid for maintenance in proportion to actual production. This experiment lets a separately paid crew complete the missed work during a different shift. It also tests a narrow exception for replacing essential assets from funds already saved.

Each row covers the same **2,304 cases** across both programme caps. The columns count successive tests. [Portfolio and cap breakdown](data/summary.csv) · [Oil, water and bank funding](data/stress.csv)

| Rule | Funded renewal | Also current on upkeep | Also protected services | Also shared gains |
|---|---:|---:|---:|---:|
| Earlier rule | 158 | 0 | 0 | 0 |
| Allow essential replacements during access freezes | 238 | 0 | 0 | 0 |
| Allow extra crews only | 153 | 121 | 121 | 40 |
| Combine replacements and crews | 233 | 185 | 121 | 40 |
| Combine with only 250 workers | 242 | 0 | 0 | 0 |
| Combine and reserve 2,500 staff before expansion | 242 | 222 | 144 | 48 |
| Combine and put deposits ahead of visits | 244 | 185 | 121 | 40 |

The annual allowance remains **$1bn within existing public investment**. Public asset orders plus training, overlap and income protection face a $65m or $130m annual cap. The total contract budget is at most $480m a year. Ordinary claims come first. Crews and eligible renewal deposits compete for the rest. Money left over stays with inherited work. A crew invoice counts once inside the public contract. Wages and imported parts are uses of that payment.

At the $130m cap, reserving staff reduced missed upkeep in 154 of 1,152 comparisons with the otherwise identical combined rule. It reduced capital purchases in 172. Job-years rose in 57, fell in 115 and were unchanged in 980. Comparing outcomes in the same setting matters because fewer installations also mean fewer future obligations. [Matched comparisons](data/paired.csv)

## When the drought interrupts orders

In cell **530**, renewable inflow falls 40% in 2030–40. Grid losses are 18%, bank funding is $1.8bn a month, programme port capacity is 4,500 tonnes annually through 2035, and the economy starts with 18,000 qualified technicians. Oil and capital costs follow reference assumptions. The Maintenance programme has a $130m cap.

Access falls below 0.50 in 2038. Expansion remains frozen in 2039–41. Under the earlier rule, $234m of assets expire each year without replacement despite an opening fund of $819m in 2039. The exception lets the operator draw on that fund for the three orders. It receives zero new public capital in those years. [Worked cases](data/examples.csv)

| Case 530 over 25 years | Unreplaced $m | Missed upkeep $m | Contracts $m | Extra job-years | Bill relief $m |
|---|---:|---:|---:|---:|---:|
| Earlier rule | 702 | 283.7 | 3,584 | 178,461 | 364.3 |
| Replacement exception only | 0 | 382.2 | 4,776 | 253,786 | 484.8 |
| Extra crews only | 702 | 56.0 | 3,857 | 183,191 | 364.3 |
| Both measures | 0 | 110.6 | 5,102 | 259,430 | 484.8 |
| Both with staff reserved | 0 | 0 | 5,092 | 255,400 | 472.4 |

Keeping equipment in service creates additional work. With both measures, installation and ordinary service exhaust the technicians available in 2048–51. Reserving staff after renewals clears the remaining $111m of upkeep, at a cost of $236m less public capital deployed, 4,030 fewer job-years and $12.4m less bill relief compared with both measures without the reservation.

**The access index still reaches 0.48.** The exception preserves equipment through the freeze but cannot replace missing water. This distinction accounts for all 206 stress cases that passed the upkeep test and failed the protection test.

## What happens to household bills?

With staff reserved and a $65m cap, all nine reference portfolios passed the protection test. The middle columns compare reference benefits with Continuation in the same setting. One job for ten years adds ten job-years. Negative bill relief means households paid more. The last column applies the protection test separately under stress. [All reference cases](data/reference.csv)

| Portfolio | Extra job-years | Bill relief $m | Stress passes out of 128 |
|---|---:|---:|---:|
| Maintenance | 143,129 | 256.5 | 16 |
| Cooling | 66,789 | 41.7 | 8 |
| Food & water | 137,794 | -320.2 | 16 |
| Enabling systems | 66,844 | -0.1 | 8 |
| Storage | 42,049 | -15.4 | 8 |
| People & culture | 132,426 | -0.2 | 8 |
| Local livelihoods | 135,813 | -346.0 | 8 |
| Trade and reuse | 99,338 | 133.9 | 8 |
| Mixed | 81,176 | -95.6 | 8 |

### Storage pricing changes who pays

In the reference Storage case at $130m, simulated battery discharge stays at **9,746 GWh** over 25 years. Yet adding crews raises household fees from $303m to $481m. The model calculates fees from effective capacity, which improves as damage falls. Battery charging and discharge use installed scale and activity, so better condition alone earns no extra discharge. This is a limitation of the storage specification. Require metered service and uptime evidence before paying for an improvement.

The [fee experiment](fees.py) reruns the accounts with ten lower battery fee levels. The multiplier applies to the base battery fee coefficient of 0.19 for all customers. The model assigns 26% of eligible fees to households. The table shows selected rates under the combined rule. [All rates and controls](data/fees.csv)

| Share of original fee | Household bill relief $m | Public contracts $m | Extra job-years |
|---|---:|---:|---:|
| 100% | -30.9 | 2,453.5 | 84,090 |
| 90% | 17.2 | 2,610.8 | 80,788 |
| 80% | 65.3 | 2,771.2 | 77,420 |
| 50% | 209.5 | 3,325.9 | 65,769 |
| 0% | 449.9 | 4,250.6 | 46,352 |

A 10% reduction moves households from a net bill increase to net relief. It requires an extra $157m from public contracts and delivers about 3,300 fewer job-years because less money goes to existing work. All ten cuts preserve the protection test in this reference case. Demand rules stay fixed. There is no estimate of willingness to pay or price elasticity.

## How the policies work

The World Bank's [May 2026 Iraq water project concept](https://documents1.worldbank.org/curated/en/099052526092071737/pdf/P513829-9134ed47-b72c-4b74-8fc5-51a57ca79d51.pdf#page=5) describes reliance on government transfers to cover water service operation and maintenance. That evidence motivates testing a payer. The [work rates and crew sizes](design.json) are illustrative assumptions across industries. They need local procurement records, service logs and independent engineering review.

**Renewals during a hold.** The [investment model](../industry.py) keeps expansion blocked when service access falls below 0.50. The optional exception applies to repair, water, dates, crops, dairy, grid, solar and storage. It allows orders up to the lesser of opening savings and expired value scaled by workshop availability. It cannot use a new public capital allocation. A wage protection failure, prior arrears, an external shortfall, delayed payments, reduced supplier capacity or oil disruption still blocks release. The ordinary bid limits for available technicians, testing, credit, foreign exchange, port space, markets and training still apply.

**Extra maintenance.** After ordinary claims, the [crew model](../continuity.py) divides available work in proportion to missed upkeep among installed operators without worker or citizen distributions. A blocked instalment prevents a visit contract. Ordinary fees and service for that year stay fixed. A completed visit reduces the deferred work and changes next year's condition. Skipped work still affects deterioration. Cumulative missed work measures annual work left undone and may differ from the cost of clearing a backlog.

| Per $1m of scheduled work completed outside the ordinary shift | Assumption |
|---|---|
| Public invoice | $1.20m including mobilisation, energy and all costs below |
| Labour | $400,000 at $8,700 per job-year, drawing on remaining qualified workers |
| Parts | $200,000 in imports and ten tonnes of port capacity. Replaced mass leaves as residual waste |
| Electricity | 0.1 GWh at $0.045/kWh, taken from otherwise curtailed off-peak supply after storage charging |
| Remaining domestic costs | $595,500 for mobilisation, equipment, local services and disposal |

Visits use the same unused import, port and labour limits after procurement. The experiment assumes dry work, equal replacement mass, no spare parts inventory and no incremental water demand. Electricity is metered monthly, with no new generator or fuel purchase. The model does not establish that off-peak supply can reach every site. It treats reservations as access to a common pool of qualified staff, with no standby payment. Only completed work pays wages. Check shift agreements and local skills before relying on that assumption.

The [seven rules](design.json) use the same 50% eligibility threshold for discretionary renewal deposits. The standard rule has neither extra visits nor an exception. The next two switch those options on separately. The combined rule uses both with a 3,000-worker ceiling, prioritising visits ahead of deposit supplements. The remaining variants change one condition from that rule. They reduce the roster to 250, hold up to 2,500 existing technicians out of expansion after due renewals, or pay deposit supplements before visits.

## How to read the results

- **Funded renewal** (`paid`) uses the [earlier tests](../renewal/analyse.py). All retirements and deposits must be covered, without operator cash gaps, missed public service payments, year-end arrears or external gaps. Every component must deliver every year and activity must stay at least 50% of effective capacity.
- **Current upkeep** (`upkeep_current`) also requires no missed maintenance across the full period. The financial tolerance is $1.
- **Protected** adds minimum annual thresholds of 0.50 for the service access index, 75% for the wage coverage proxy and 99% for the essential electricity allocation. Wage cover compares project jobs plus income protection in job equivalents with displaced work. The service index includes connections, shortages and population pressure. Neither measure verifies the circumstances of individual households.
- **Shared** also requires more job-years, positive bill relief and lower cumulative unmet spending than Continuation under the same conditions. Across the main study the peak annual household funding gap ranges from $29.86bn to $30.75bn. Household income, transfers, savings and survey coverage still need reconciliation. No run passed the broader national test.

The [stress design](../sweep/design.json) varies seven factors. Oil sales and public receipts are 80% or 100% in 2030–34, renewable water inflow 60% or 100% in 2030–40, and annual port space 4,500 or 85,000 tonnes in 2027–35. Across 2027–51 grid losses are 18% or 32%, monthly bank funding $1.1bn or $1.8bn, technicians 18,000 or 31,500 and capital costs 100% or 128%. The [reference setting](../renewal/design.json) uses 25% losses, normal oil, water and costs and the higher port, workforce and funding levels. Cooling demand stays at reference, AI eligibility at 32%.

For each of 128 stress settings and one reference, nine portfolios × two caps × seven policies plus one Continuation give **16,383 runs, 409,575 simulated years and 4,914,900 monthly accounts**. Of these, 2,451 are matched controls from the previous study. Ten additional fee simulations are separate, with two repeated controls. Across the main grid, 16,128 stress interventions exclude 128 Continuations and all 127 reference runs. All cases count the full proposed Baghdad railway once.

## Reproduce the study

Run from `national/` with Python 3.13 and fresh output directories. The model and tests use the standard library. See the [input and output hashes](data/receipt.json) and [monthly balance checks](data/residuals.json).

```sh
python3 -B -m unittest -q
python3 -B -m upkeep.analyse upkeep/data --check
python3 -B -m upkeep.case /tmp/iraq-530 --cell 530 --package Maintenance --limit 130 --mode reserve
python3 -B -m upkeep.batch /tmp/iraq-upkeep-new --workers 6
python3 -B -m upkeep.analyse /tmp/iraq-upkeep-new
diff upkeep/data/receipt.json /tmp/iraq-upkeep-new/receipt.json
```

The [case exporter](case.py) writes all operator, transaction, monthly, regional and household records with both annual comparators. Choose any programme cap above zero up to $520m. `held_renewal_m` in applications identifies orders funded during an access hold. `visit_work` is scheduled work completed in $m, `visit_cost` is the invoice inside the public contract and `visit_limit` identifies the tightest limit. In aggregate tables, `_m` on money denotes USD millions, `_mm3` million cubic metres and `_pp` percentage points.

The [analysis](analyse.py) checks all common control fields, reconciles totals, rebuilds the comparisons and reruns the fee tests. CI also reruns selected full cases. Matching calculations establish reproducibility. Independent service and financial data are still needed to validate the results. To typeset this edition, install ReportLab 4.5.1 and run `python3 -B -m upkeep.brief /tmp/iraq-upkeep.pdf`. Review the narrative if the inputs change.
