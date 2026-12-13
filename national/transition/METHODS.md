# How work, ownership and public advances enter the accounts

[Results](README.md) · [English comparison](READER.md) · [Task model](TASKS.md) · [Research](INNOVATION.md) · [All settings](settings.json)

## Transition schedules and household continuity

[The timing and electricity study](CONTINUITY.md) documents the 4,320 matched paths, overlapping controls and additional stock and transfer identities. See [the schedules](schedules.py) for named examples. The baseline below preserves the original capital-first experiment. Optional settings change rollout duration (`phase_years`), the minimum observed parts access for new orders (`parts_min`), compensation weights (`priority_share`), the opening escrow and duration (`bridge_m`, `bridge_years`) and eligibility of metered new electricity (`new_supply_share`). Fractional inputs range from zero to one. Years must be positive integers. These policy choices carry no legal status.

## Change one assumption

From the repository's `national/` directory use Python 3.13. The first examples require only the standard library. Omit `--year` for all 25 years. A trace writes the whole path to a **new** file, even when one year is printed.

```sh
python3 -B -m transition --policy private --level near --research learning --year 2051
python3 -B -m transition --policy citizen --level near --research learning --year 2051
python3 -B -m transition --future normal --change '{"protect_first":1}' --year 2028 --trace protection.json
python3 -B -m transition --future embargo --change '{"protect_first":1}' --year 2051
python3 -B -m transition --level modest --change '{"tasks":{"potential":1}}'
python3 -B -m transition --change '{"tasks":{"tasks":{"care":{"potential":0.12,"review":0.4}}}}'
python3 -B -m transition --change '{"choice":0.42,"security_response":0,"price_share":0}'
python3 -B -m transition --policy mixed --change '{"private":0.1,"mutual":0.45,"local":0.2,"universal":0.25}'
python3 -B -m transition --research stagnant --change '{"events":{"2031":{"quality":1.1}}}'
python3 -B -m transition --research partner --change '{"innovation":{"response":{"salt":0}}}'
python3 -B -m transition --change '{"national":{"migration":0.003},"regional":{"allocation":"need"},"credit_m":0}'
```

The browser compares saved results immediately. Its custom JSON prepares replay commands. It does not estimate the effect of edits in JavaScript. Monetary inputs ending in `_m` are millions of constant USD. A basket is USD per adult per year. Changing `tasks` edits technology or individual task terms, `innovation` edits test and process assumptions, `contracts` edits [procurement](../adaptive/plans.json), and `regional` edits [regional orders](../coupled/policy.json). Shared spending, basket, power, water and credit settings belong at the top level. `events` supplies [dated overrides](../adaptive/worlds.json). `national` accepts other [inherited drivers](../inputs/drivers.json), including demographic paths. Give a shared driver only one source. A later event replaces an earlier value. Invalid names, impossible shares and overdraws are errors. Technical eligibility can reach 100%. A very high spending request competes for the actual funding and resource envelopes.

## Evidence and assumptions

| Kind | What to inspect |
|---|---|
| Observation | [Census areas](../inputs/governorates.csv), [survey definitions](../atlas/LABOUR.md), [source register](../atlas/REGISTER.md), [financial and service anchors](../inputs/anchors.json). Survey geography and dates differ. Halabja remains inside the Sulaymaniyah reporting group. |
| Estimated or synthetic | Household income bands, private payroll exposure, regional allocations and annual working time. The [2021 Iraq Labour Force Survey](https://www.ilo.org/sites/default/files/wcmsp5/groups/public/%40arabstates/%40ro-beirut/documents/publication/wcms_850359.pdf#page=34) distinguishes usual and actual hours. The default 2,000 annual hours per employed person is a modelling convention. |
| Speculative technology | The [ILO exposure framework](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure) motivates task analysis. No ILO estimate supplies these future adoption, energy, review, care or error rates. All 12 task mixes, equipment costs and learning assumptions require local evidence. |
| Policy | Reallocation priority, borrowing for regional orders, ownership shares, rebates, compensation, protection priority and reserve retention are selectable. They have no status as Iraqi legal requirements. |
| Identity | A paid input has a counterparty, an hour cannot be used twice and only commissioned equipment can deliver service. [Shared checks](pinned/settlement.py) enforce allocation and matched production without prescribing the split. |

## What happens in a year

1. **Open the national books.** [Configuration](config.py) uses the existing [chain economy](../choices/) and [coupled baseline](../coupled/base.py). Existing AI use, salaries, pensions and their financing remain in the reference. The task order covers remaining labour only. The higher-population case changes births and migration independently of dividends. The other paths inherit the technology study's dated shocks. The same full proposed Baghdad rail service, investment, power and renewals enter once. Dedicated workshop time is reserved before new tenders and excluded from task eligibility.
2. **Pay real orders.** [The regional order book](../coupled/orders.py) funds debt service, upkeep, the general service programme, [equipment and power](../adaptive/integration.py), training and local bids. The standard annual capital reallocation ceiling is $19.4bn, subject to remaining settled investment after the railway. The service target ramps to $10bn. Regional loans have a $550m line, 20% draw share and 4% rate. These choices are illustrative. No new sovereign or unlimited commercial credit pays the automation bill. Automation uses up to $6bn of the residual envelope. Committed orders consume cash, foreign currency, hiring capacity, energy and water before remaining local utility demand is dispatched.
3. **Price labour and machines.** [Pathway](pathway.py) calls [task orders](tasks.py) with five pools of conventional hours covering the background economy, service, training, construction and operation. The earlier service seat lease is off. The 30% ceiling and fixed 42% time rule remain only in historical modes. Contracts initially reserve labour for human fallback. A technical job supporting the machines is additional work. Paid capacity starts next year and expires by vintage. The fraction of labour released excludes errors, human review and outages. Staff already displaced by cancelled investment cannot be released again. Prior to settlement, gross work orders can therefore reserve more machine resources than ultimately needed. A failed machine task falls back to the original labour requirement, assuming that people remain available for reassignment.
4. **Deliver services.** The default redeploys 15% of released general-service time to additional service throughput, charging extra utility needs. Only dispatchable activity earns credit. Other released hours reduce human work. The [regional model](../coupled/REGIONS.md) accounts for foregone investment and competing utilities, the Baghdad pilot, food and habitat work. Active tasks, equipment trials and cell orders are different activities. Overlap between real suppliers would need measurement. The [UN ecosystem accounting framework](https://seea.un.org/en/methodology/ecosystem-accounting) motivates separate physical quantities. The local habitat proxy and cultural participation are simulated measures, with no automatic financial valuation.
5. **Trace the payment.** Current automation operation and investment are public advances within the already funded orders. The pool receives the programme wage saving after ordinary withholding and the estimated displaced portion of wider earnings. The latter equals 75% of positive baseline household income remaining after salary, pension and displaced legacy labour allowances, multiplied by the share of inherited hours actually released. This proxy avoids treating public payroll as a second distributable saving. It does not identify actual employment contracts. No sale or new GDP is booked for an hour saved.
6. **Apply the payment rule.** The opening reserve reimburses outstanding advances first. Under the default, the remaining realised savings pay the Treasury up to its unrecovered cost. The remainder faces the selected tax, 12% in the reference. The protection request is 80% of current displaced earnings above their lowest annual value in the current and preceding five years. This approximates overlapping cohorts. It is not a guaranteed individual entitlement. Compensation stops at available after-tax cash. With `protect_first=1`, current operations still come first but collection of public capital can wait for compensation. Any shortfall in the target and any balance still outstanding are distinct records. An advance carries no extra assumed interest. It has already displaced spending and is never added to debt again.
7. **Share only the remainder.** After payment and tax, 10% of remaining cash goes towards renewal up to the fleet replacement value. The reserve can reimburse later bills. Deferred task upkeep or overdue project debt normally holds back distribution, selectable through `hold`. This can leave large balances when water, power or import access binds. A prior excess above replacement needs can be released when service resumes. A 15% customer rebate precedes the ownership split. A zero rebate retains market pricing. This is a pass-through hypothesis, without an endogenous competition model. Reinvestment is partial. Future replacement and upkeep needs remain visible. Treasury receipts affect subsequent capital displacement, with no advance purchase against promised savings.
8. **Compare claims.** The four return shares sum to one. Private cash goes to the owner group. Citizen dividends are equal per adult. Cooperative income follows area earnings and relative participation weights of 1.25, 1.1, 1 and 0.65. Bill credits favour low-income households and carers with relative weights of 2, 1.7, 0.72 and 0.25. These are normalized by population. Credits cannot exceed the delivered service contract or a quarter of the aggregate baseline basket. Unused credits pass to equal dividends. Credits cover existing bills and add no second unit of service. Rebates use the baseline income weights as a spending proxy. `disposable` includes these benefits. `liquid_usd` excludes the portion applied directly to bills. The model compares ownership of the return stream, without transferring the entire inherited asset stock.
9. **Reconcile cash and time.** Regional disposable income sums to the household account. National value-added change equals household contribution plus incremental Treasury receipts and firm cash change. The latter includes retained balances. The [monthly ledger](../coupled/ledger.py) uses inherited payment dates and checks the goods, fiscal, foreign currency and utility balances. The monthly distribution subledger follows the same calendar. Opening reserve plus displaced earnings equals closing reserve plus Treasury receipts, compensation, rebates, dividends, bill payments, cooperative and private returns. Annual technical decisions are not re-optimised each month.

## What an hour means

Baseline work equals inherited employment times annual hours. The model deducts cancelled and automated work, adds actual programme labour and counts technical support once. A paid equivalent divides remaining hours by the hours convention. It does not count people with jobs. The per-adult denominator includes adults outside paid employment.

Four synthetic groups have weights of 17.5%, 15%, 47.5% and 20%. Each has 168 weekly hours. Personal needs occupy 77. Paid work, travel, imposed care and unwanted idle time reduce available time. Care is split into service relief, freely chosen care, imposed care and unmet need. The care coverage proxy is service access times the share of care needs met. Clinical health is unknown. At baseline the freely available fraction of lost hours is 25% plus up to 75 percentage points as household security improves. Both the floor and response are editable. The earlier 42% experiment sets the floor to 0.42 and the response to zero.

The model allocates optional parts of released time to study, creativity and voluntary activity. These and chosen care are subsets of available time. The security measure multiplies available hours by service access, affordability and care coverage before the service adjustment. The [affordability calculation](../coupled/living.py) assumes uniform variation around each group's mean. Income weights, preferences and responsiveness are hypotheses. The gap between owner and low-income secure hours is a distributional contrast, not a complete measure of inequality.

## Replay the published experiment

```sh
python3 -m pip install duckdb==2.0.1
python3 -B -m unittest discover -s transition
python3 -B -m transition.public --jobs 4 --check
python3 -B -m transition.schedules --jobs 4 --check
python3 -B -m transition.power --jobs 4 --check
python3 -B -m transition.continuity --jobs 4 --check
python3 -B -m transition.explore --check
python3 -B -m transition.controls --check
python3 -B -m transition.campaign --jobs 4 --check
python3 -B -m transition --future normal --design near-citizen-learning-standard-rebate-responsive --verify --year 2051
python3 -B -m transition.receipt --check
```

Each of three technology levels, five distributions and four learning assumptions crosses two price rules, two time responses and two fiscal packages. The lean package sets a $14bn ceiling, $6.5bn service target, no new regional credit, a 5% incremental tax and one year of overlap. Each of the 480 designs faces the same six futures. The original 360 reader paths are the standard fiscal, rebate and responsive-time subset. [Checks](public.py) require identical dated quantities within each five-way ownership contrast. The [search](campaign.py) repeats this across the wider experiment. Its four objectives maximise mean secure time and the worst closing lower-income time across futures, and minimise mean cumulative programme imports and water use. Numerical failures retain an error and prevent release of an incomplete comparison. Economically adverse paths stay in the results.

Run identity is source hash, design and future. A trace records all edited settings, task terms, 25 bids, 300 months, 450 local years with household groups and terminal obligations. The model is deterministic. The [supplemental pins](pinned.json) bind specialist revisions separately from the older historical input manifest. The receipt verifies both. To rebuild changed outputs, omit `--check` on the production commands, review the narrative against the changed findings, render `python3 -B -m transition.brief` with ReportLab 4.5.1, Carlito and Liberation Serif, and generate the receipt last. Run `python3 -B -m transition.pin` only when intentionally updating committed companion revisions.

**Interpretation limits.** Prices, employment and bank credit in the inherited national path are not re-solved through economy-wide markets. The new hours, household payments and programme accounts reconcile against that path. Local labour fallback, water availability, task accuracy, voluntary behaviour, substitution costs and exposure to supplier failures all need evidence. The default annual envelopes are scenarios. They do not establish an Iraqi funding commitment.
