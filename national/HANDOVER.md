# What happens to a worker when a machine takes over?

[Download the offline timeline](../docs/iraq-worker-transition.html) · [Compare 18 cases](../docs/data/iraq-worker-cases.csv) · [Trace each cohort](../docs/data/iraq-worker-cohorts.csv) · [Compare household groups](../docs/data/iraq-worker-groups.csv) · [Reconcile annual accounts](../docs/data/iraq-worker-annual.csv)

The managed handover is a standard national comparison built on [Basket first](README.md). It tests a policy. The universal share and service rules are equal from the first month. Earnings, accrued claims, voluntary foreign income and temporary protection can differ. A higher salary, a spouse’s income or a dividend never removes the common entitlement.

**The central uncertainty is how much additional output people can depend on.** In this simulation, an Iraqi packing worker loses paid shifts and eventually lives on the common order without a wage or a transition payment. With only minimum orders counted, the same worker still needs protection in 2050. Neither case verifies real access. Public care reaches only 17.2% of modelled national need in 2050.

## One worker, three other residents

A Nineveh packer starts with 150 hours and 620,000 IQD each month. In January 2027 the firm gives notice. The manufacturing task first releases hours in January 2028. The worker chooses income protection. By June the shift is down to 75 hours. The sales and payroll accounts use the same price index.

| June 2028 per person | Packer | Student | Unpaid carer | Foreign translator |
| --- | ---: | ---: | ---: | ---: |
| Common domestic order, IQD | 257,771 | 257,771 | 257,771 | 257,771 |
| Domestic earnings, IQD | 387,867 | 0 | 0 | 0 |
| Employer bridge, IQD | 387,867 | 0 | 0 | 0 |
| Foreign earnings or remittances, USD | 0 | 0 | 80 | 1,200 |
| Voluntary exchange, USD sold | 0 | 0 | 20 | 420 |
| Resulting wallet credit, IQD | 0 | 0 | 26,000 | 546,000 |

The table isolates selected flows. The reader also shows distributions, pensions, old rights, ordinary purchases, balances and the additional care payment for the disability or care group. Care responsibilities and care-benefit eligibility are separate facts.

## Which rule can support a handover?

Each row below reruns the coupled economy. Costs are cumulative employer payments for the weighted examples in billions of model dollars at 1,300 IQD per USD. Employers pay IQD. These costs are separate from the international equipment loan.

| Scenario | Support 2027–50 | Cohorts still due in December 2050 | What changes |
| --- | ---: | ---: | --- |
| Managed handover | 4.83 | 0 | Share complete additional baskets according to net hours released |
| Minimum only | 8.51 | 3 | Preserve the whole transition gap beyond basic provision |
| Count all deliveries | 4.47 | 0 | Include even discretionary family orders in the taper |
| Gradual installation | 3.70 | 2 | Modest technology path and a 36-month ramp |
| Fast installation | 5.00 | 0 | Full exposure as soon as the equipment operates |
| No paid learning uptake | 6.69 | 0 | The assembly worker declines training |
| Half taper | 5.73 | 0 | Each additional real IQD replaces 0.50 IQD of protection |
| Quarter taper | 6.76 | 1 | Each replaces 0.25 IQD |
| No additional family demand | 7.67 | 3 | No additional deliveries qualify for sharing |

A low support bill can mean few hours were released. Read the cost alongside remaining hours, unmet needs and earnings. In the managed comparison, the last month with a claim is December 2030 for the assembly worker, December 2031 for the technician, February 2043 for the grower, February 2044 for the packer and February 2045 for the driver. A later loss of supply can restart protection. The voluntary reduction and the four people outside domestic payroll have no transition claim.

With no new buyers the economy stops in January 2050 when protected inputs require another $644.921 million. The case table records the stop. There are no invented end balances or convergence dates for that path.

## How the four records fit together

The [opening panel](iraq/life/data/worker_cohorts.csv) consists of ten synthetic contracts or circumstances, weighted to represent 126,000 people within the existing household groups. Weights, employers, roles, ages, choices, locations, earnings and currency elections are illustrative. There is no linked Iraqi personnel register. The fixed panel ages over 24 years and has no births, deaths or unplanned job changes. Its sample weights cannot estimate a nationwide compensation budget.

| Monthly ledger | What to inspect |
| --- | --- |
| `worker_roles` | Opening role, age, sector, household group, region, care duty, planned release, actual task saving, notice, choice, paid learning, new hours and unpaid wages |
| `resident_provision` | Basic order, shared growth, care, elective orders, local price, usable services, coverage, lost deliveries, ordinary IQD flows and closing balance |
| `transition_support` | Lost earnings protection due, old claims, payment, outstanding amount, separate opening wages, contract rights and pensions |
| `personal_fx` | Opening USD, foreign wages, remittances, elected sale, actual sale, IQD credit, rate and retained USD |

Join on `year`, `month` and `person`. Each amount is per person. Multiply by `people` once to recover the weighted flow. For a group comparison use the household group plus region and keep repeated residents separate. Each group retains its non-panel population. The panel starts with no assigned cash or USD, leaving pre-existing group savings with other residents.

### 1. Notice before any lost hours

An opening role can be employed, contracted, self-employed or an enterprise. A notice records the proposed task change before any release. The worker’s choice is an input made before assignment. A worker can accept shorter hours, select protection, learn, transfer or voluntarily reduce hours. The default transition takes twelve months after the task starts saving time. A shared task releases the observed saved proportion. A dedicated line can replace a full shift only within the remaining task hours. Contracts draw in panel order from one monthly pool per task. Technical roles draw from the shared operating and maintenance hours. New roles have no opening earnings.

The assembly worker has six months of learning at 80% of the previous hourly rate on released hours. The transfer rate defaults to the old rate. Unfilled technical hours cannot be booked as a paid transfer. Private payroll funds earnings including courses and transfers within each group’s existing wage allocation. Pensions use their existing group allocation. Unpaid amounts carry forward. The panel assigns existing jobs and pay within the national totals. It does not simulate a separate labour market or national training infrastructure.

### 2. Divide domestic deliveries only once

The [issuer](iraq/life/issuance.py) serves the current basket and outstanding claims before additional family orders. Each delivery credit settles against its purchase immediately. This produces no extra cash balance. Household shopping rebates cannot reduce a later universal entitlement in this run. A separately priced care supplement follows the existing eligibility rule.

The default growth policy divides the already delivered additional order into a common part and an elective remainder. Let each positive basket weight be the required share of a category. For each category divide the value actually delivered on additional orders by its required share. The smallest result is the value that fits the complete basket mix. If one required line is absent the result is zero.

```text
net hours share = max(0, saved hours − operation and maintenance hours) / gross hours
shared growth   = complete additional basket value × net hours share
common IQD      = basic order IQD + shared growth per resident in IQD
```

Zero gross hours give zero shared growth. **This allocation rule is a design choice.** Saved hours describe the national production schedule. They cannot establish the causal contribution of a particular machine. The calculation uses delivered category values and assumes equal allocation within groups. Neither unfilled orders nor hours on their own create money. Residents can decline orders. The zero-demand comparison removes all additional purchases together. Individual shopping choices within a cohort remain unobserved.

The model reaches 97.1% net time released in 2050. In December the common amount is 3,472,108 IQD, of which only 244,034 IQD is the basic order. The growth portion depends on the extraordinary output and household demand assumptions in [the scale review](../docs/iraq-calibration.md). A smaller realised delivery lowers the share immediately.

### 3. Replace involuntary loss without a deadline

Before the first involuntary change, record the last month’s common order, care supplement and usable services at local constant prices. Compare the current real bundle with that reference each month. Reprice only the positive difference at the current local quote. Lost earnings compare chosen hours at the old indexed rate with current contracted pay including learning and transfers.

```text
tapered amount = max(0, lost earnings − taper × real improvement at today's prices)
essential gap  = max(0, local need − basic order − care − usable services − contracted pay)
bridge due     = min(lost earnings, max(tapered amount, essential gap))
```

The taper ranges from zero to one. A small rise in usable provision cannot reduce the benefit by more than that rise. A voluntary reduction has zero compensable loss. Private savings, foreign earnings, variable dividends and the elective remainder stay outside the taper. Arrears remain claims even after new eligibility ends.

The [settlement](iraq/life/settlement.py) reserves invoices, outstanding equipment principal, payroll and prior commitments. Remaining opening producer liquidity pays accrued wage and contract claims first, the current and unpaid bridge second and voluntary FX purchases third. Insufficient funds are allocated proportionally within a priority. A failed FX sale leaves the resident’s dollars in place. Transfers enter closing household cash for the next month’s orders. The ordinary spending rate follows the household group. The model has a pooled producer account, so insolvency and insurance by individual firm remain open questions.

The gain statement traces an identifiable saving from delivered food processing after servicing and replacement. First remove the price benefit already received at checkout. Limit the remainder to settled operating funds after imports, investment, debt service and prior ownership claims. Match renewal needs, worker protection, the common return at the resident ownership rate and funded public projects in that order. Leave any unmatched value unassigned. These are attributions within existing flows. The resident return is reserved once and paid next month. `gain_dividend_iqd` is part of `distribution_iqd`. In the managed run, $3.88bn equivalent of the $4.83bn worker payments matches these gains. The balance requires other producer cash.

### 4. Close two currency accounts

Foreign wages and remittances enter private USD balances. A resident normally offers a chosen fraction of new receipts. A dated election can replace that instruction, including a sale out of savings or a zero sale. A dealer uses available producer IQD. Each settled dollar reduces personal USD, credits 1,300 IQD once and enters closing available national FX once. There is no promise to exchange IQD back into dollars. The rate is an assumption.

Over the simulation the panel receives $2,269.44m, sells $780.64m and retains $1,488.80m. The annual FX identity adds sold dollars to opening reserves, export receipts and net financing, then deducts imports and foreign returns. Retained dollars never enter reserves. A seller’s collected export receipts already appear in exports. Subtract direct imported inputs after domestic replacement and selling fees. For tracing, match positive net receipts to existing payroll first, then record the remainder. The payroll exchange has both USD and IQD denominations. It is an allocation of existing receipts inside consolidated accounts. The study cannot identify the actual exporter employing a given worker.

## When can people rely on the common provision?

The conservative test compares the base order, care supplement and usable services with local needs including the personal allowance. The separate `common_coverage` includes shared growth. A failed service-quality check or a wait beyond the agreed days removes the service value. The test also rejects a missing basic payment or a short physical food or clothing order. Extra purchases and financial balances cannot repair those tests.

`financial_from` is the first month of the final uninterrupted successful run through December 2050. `independent_from` additionally requires no bridge payment or outstanding bridge claim. The group table requires every cohort in that group to pass, using the latest start date. Its last-month amounts and hours are weighted means per example resident. A blank means the condition failed at the end. Someone may still choose to earn a wage. A 25% price premium in Nineveh or a 30-day wait against seven agreed days in Anbar each causes 288 failed cohort-months. A lost food line in June 2035 fails all ten cohorts that month.

Absent local evidence, the calculation assumes the national price and service value while labelling access **unverified**. The regional scenarios are stresses applied to an entire service bundle. They cannot certify housing, travel, service quality, actual consent, waiting times or individual access. [Field evidence](FIELDWORK.md) is still needed.

## Reproduce or change the terms

Run from the repository root with Python 3.13. Choose fresh output directories.

```sh
python3 -B national --handover --out worker-run
python3 -B national --economy --terms worker-run/terms.json --out worker-replay
python3 -B scripts/worker_transition.py --check
```

Use `python3 -B national --handover --year 2028` to inspect December 2028 under `december_per_resident`. The single case includes the four tables with a `programme_` prefix, transactions and the underlying statements. The complete national build writes the same four tables without the prefix alongside `handover_monthly.csv`, `handover_fx.csv`, `handover_terms.json` and `handover.html`. Run `python3 -B national --audit` after building. The public [yearly table](../docs/data/iraq-worker-annual.csv) uses millions of model dollars for flows, except `export_payroll_iqd_m` in millions of IQD. Basic and growth IQD are per person in December. Opening and closing FX and remaining claims are stocks.

To test an alternative, edit a copy of `worker-run/terms.json`. Under `policy.handover` set `share_basis` to `minimum`, `balanced` or `all`. Set `taper` to 0.5 for a half taper. For a translator who sells $1,600 from current and saved receipts in February and keeps everything in March, replace `fx_sales` with the following object.

```json
{
  "2027-02": {"remote": 1600},
  "2027-03": {"remote": 0}
}
```

The [case generator](../scripts/worker_transition.py) contains the dated physical shock, regional price and access inputs, adoption, training, transfer wages, export orders, collections and imported component stresses. Run without `--check` to rebuild the published CSVs and offline timeline. With Playwright and Chromium installed, run `node scripts/check_handover.cjs` to exercise all resident months.
