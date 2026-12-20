# What makes life better in Iraq?

[Current public guide](../GUIDE.md) · [Run the live planner](https://modernecotech.github.io/cylinder_seal/) · [National study comparisons](../NATIONAL_RECORD.md)

**Who this is for**

Researchers reproducing the national studies and their published accounts. This directory contains the Python research model and earlier experiments. The [Rust planner](../planner/README.md) calculates new public scenarios. Results from these models can differ because their inputs and versions differ.

**Start here**

[Choose the calculation](#choose-the-calculation) · [Find the evidence](#find-the-evidence) · [Reproduce a path](#reproduce-a-path) · [Check the historical comparisons](#current-checks-and-historical-replay)

The [original ten-package comparison](published/) covers 2027–2051. Its generated README preserves the original budget, prices and scenarios. See [the study catalogue](STUDIES.md) for the sequence of subsequent experiments.

Use the [public guide](../GUIDE.md#read-the-money-correctly) for the distinction between a request, a delivery and a payment. For the research cases, start with [household access, security and choice](EVERYDAY.md). Test quality, time residents control and the option to decline paid work or purchases. A fall in paid hours can reflect a lost job. Leave leisure and satisfaction unknown without direct observations. Assess funding against the [documented national path](GATEWAY.md#what-can-iraq-finance) alongside the full ambition.

**Use the whole country for every national result.** Begin with the complete population, paid hours and realised national flows for each period. Reconcile regional totals to Iraq. Where registers are missing, state what aggregate records can establish and leave unobserved individual outcomes unknown. Do not project a selection of households or jobs onto the country.

**Reconsider the work itself at every revision.** Describe the outcome a resident wants. Test whether a journey, purchase or task can disappear, whether existing equipment can serve a second purpose and whether an entirely new service could do better. Compare each change against the same national starting point, then test combinations and disruptions. For every limit, identify its physical, contractual or financial cause. Vary inherited policy assumptions, report what would release a bottleneck and cost that response. Keep failed alternatives visible. [See the household, service and tourism comparisons](EVERYDAY.md).

The [paid trial requirements](FIELDWORK.md#paid-trials-before-production-expands) connect documented procurement, customer receipts and measured productivity to the [national comparison](../NATIONAL_RECORD.md#what-would-need-to-be-demonstrated). Use the private review command for de-identified records. Published readers contain no submitted trials.

[Open Iraq](GATEWAY.md) connects surveyed industries, material throughput, additional infrastructure, paid qualifications and home production of AI and robots to national trade and provision. Compare the recovery and disrupted oil paths separately from the earlier national cases.

[Who gets the next hour?](FREEDOM.md) compares voluntary hours, paid time, actual orders, the dividend account and public proposals within Open Iraq. [Download the reader](../docs/iraq-freedom.html) for the national dashboard and 60-line capability register.

[Everyday life, services and tourism](EVERYDAY.md) compares how the same commitments might be met differently. It separates ten household priorities, service use, the housing backlog, time, life evaluation and earnings abroad.

**Exceed Norway’s Human Development Index by 2050.** [Track the national goal](HDI.md) alongside the right to essentials from the first month. A country average cannot establish universal access.

## Explore the country offline

The [browser planner](https://modernecotech.github.io/cylinder_seal/) calculates the current scenarios. [Additional orders](../planner/PROGRESS.md#additional-orders) use current demand and the [public transport plan](../planner/PROGRESS.md#public-transport-and-local-manufacturing) tests rail service and local fleet equipment against commissioned routes. Its desktop and browser targets share Rust code and use local Parquet inputs. The [national comparison](../planner/README.md#national-comparison) lists the remaining differences. The research studies below retain their original assumptions and results.

## Choose the calculation

The [national comparison](../NATIONAL_RECORD.md#which-national-scenario-am-i-reading) uses constant 2024 prices. Read the [baseline and scale audit](../docs/iraq-calibration.md) before interpreting the results. The model assumes customers, programme costs and production schedules. A paid order alone cannot establish physical access.

| Calculation | What it answers | Run from the repository root |
| --- | --- | --- |
| [Processing freight in Iraq](TRANSIT_WORK.md) | What could local assembly, testing and packing earn on shipments passing through Iraq? | `python3 -B scripts/transit_work.py` |
| [Making Iraqi supply convenient](LOCAL_VALUE.md) | Can a local bid win on total cost and still cover the workshop’s costs? [Test a quote](../docs/iraq-local-value.html). | `python3 -B scripts/local_value.py` |
| [Health and education through 2050](HDI.md) | How many accredited school years, operating facilities and paid services would it take to exceed Norway? | `python3 -B scripts/attainment.py` |
| [Open Iraq](GATEWAY.md) | How do open trade, local machinery and early grid renewal affect household security? | `python3 -B scripts/gateway.py` |
| [Trading routes and desert communities](CROSSROADS.md) | What would shippers pay Iraq, where can residents take part and what changes HDI? | `python3 -B scripts/crossroads.py` |
| [From Iraqi services to new industries](MAKERS.md) | Which offers improve both household purchases and foreign earnings? [Offline comparison](../docs/iraq-makers.html) | `python3 -B scripts/makers.py` |
| [If new customers take longer](FX_CONTINUITY.md) | What could earlier FX saving protect, what would households give up and when would the plan fail? | `python3 -B scripts/fx_continuity.py` |
| [Protect the opening household order](SUPPLY_RESPONSE.md) | Which products fall short during an oil disruption and can voluntary off-peak work and early tooling help? | `python3 -B scripts/supply_response.py` |
| [What is already built or underway?](HOUSING_PIPELINE.md) | Reconcile opening homes, cost to finish, handovers, affordability of temporary housing and new orders. | `python3 -B scripts/housing_pipeline.py` |
| [What can existing cement works supply?](HOUSING_CEMENT.md) | Compare finishing, repairs, new designs and the cost and timing of adding capacity. | `python3 -B scripts/housing_cement.py` |
| [When can housing catch up?](HOUSING.md) | Follow each paid repair and new build to handover, with the local and foreign costs. | `python3 -B scripts/housing_continuity.py` |
| [Where can families stay during construction?](ACCOMMODATION.md) | Compare occupied leases, earlier repairs, remaining gaps and digital IQD funding. | `python3 -B scripts/interim_housing.py` |
| **Basket first** | The default reference for both national readers and the dashboard export. Can production cover the household order without wages? | `python3 -B national --economy` |
| **Managed handover** | Can Iraq also supply care, train staff, protect displaced earnings and settle personal FX? It uses separate population and financing assumptions. | `python3 -B national --handover` |
| **Shared prosperity** | Reproduce the earlier industrial workbook, growth charts and detailed FX tables. | `python3 -B national --economy --terms national/iraq/life/prosperity.json` |

The common horizon ends in 2050. Some stress tests stop earlier. Use `--out` with a fresh directory for the underlying accounts. The [loan comparison](FOREIGN_EXCHANGE.md#reproduce-the-comparison) shows how much each case actually borrows and repays. The independent `--programme-study` continues through 2051.

## Find the evidence

| Task | Entry point |
| --- | --- |
| Explore the [Arabic and English national briefing](../docs/iraq-briefing.md) | `python3 -B scripts/briefing.py --check` |
| Follow [Iraqi machines making further machinery](MACHINE_TOOLS.md) | `python3 -B national --machine-tools --out machine-run` or `python3 -B scripts/machine_tools.py --check` |
| Compare [AI progress, robotics and Iraqi production](TECHNOLOGY.md) | `python3 -B national --technology-transition --out technology-run` or `python3 -B scripts/technology_transition.py --check` |
| Follow [the national transition through automation](HANDOVER.md) | `python3 -B national --handover --out worker-run` or [download the national timeline](../docs/iraq-worker-transition.html) |
| Reproduce the reference | `python3 -B national --economy --terms docs/data/transition-terms.json` |
| Check the opening, demographics, trade flows and buyer stresses | `python3 -B scripts/calibration.py --check` |
| Test orders and access with private observations | [Field checks, budgets and appeals](FIELDWORK.md) |
| Rebuild a published result | [Table inventory and generation commands](../docs/data/README.md) |
| Inspect earlier research | [Study guide](STUDIES.md) and [preserved archive](../archive/README.md) |
| Explore payments separately | [Payment prototype](../docs/payment-scenarios.md) with Rust, mobile clients and database migrations |

The national Python model reads local inputs. Its generated reports live in `national/output/`. The prototype dashboard, mobile apps and database have no live connection to these accounts. No simulation issues a spendable balance.

**Start with domestic orders.** The main national run creates digital IQD for additional local goods and services as they reach residents. Follow the issuer, households and suppliers together in [the monthly accounts](SETTLEMENT.md). The earlier revenue-only rule is a comparison. No financial account or payment service is connected.

[Project and family example](../README.md) · [Monthly accounts and assumptions](SETTLEMENT.md) · [Production catalogues](ECONOMY.md) · [Prior studies](STUDIES.md)

[Can families rely on the basket?](../docs/iraq-sustainability.md) · [Bridge terms and stress cases](../docs/data/iraq-security-cases.json) · [Monthly loans and repayments](../docs/data/iraq-security-months.csv)

[How shortages trigger investment](SETTLEMENT.md#how-the-plan-responds-to-shortages) · [Yearly decisions](../docs/data/iraq-feedback.csv) · [Monthly cash and prices](../docs/data/iraq-feedback-monthly.csv)

The national comparison measures a resident’s ability to meet essential needs and retain a personal allowance without earnings or dividends. It runs offline with Python 3.13 and the standard library. From the repository root, run

```sh
python3 -B national
python3 -B national --audit
```

Open `national/output/iraq/index.html`. The build runs the national transition with dated population anchors, funded care recruitment, seasonal water allocation, grid replacement, employer insurance and a dividend from prior net operating cash. It publishes four monthly ledgers, regional provision, terms and `handover.html`. The audit reconciles 288 national months and 5,184 governorate months against the entire population and payroll. Both national readers and the single-case command open on **Basket first**. Keep the generated `parts/` directory alongside the HTML files, including when copying the offline readers. Choose Plan 054 to revisit the previous care budget. Compare **Services at actual input cost** to isolate the investment and care budget changes. Select **Iraqi AI, robotics and human development** for the earlier service rules. Compare the earlier plan with the same savings withdrawals to isolate changes in policy. Choose **Higher resident payment** to see how earlier income competes with funding public work. This combines [domestic machinery production](SOURCING.md) and [early foreign credit](FOREIGN_EXCHANGE.md) with [electricity expansion, AI, robotics and the service economy](PRODUCTIVITY.md). Compare real growth, paid hours, services delivered and household purchases. Use the year slider to inspect construction and commissioning.

Select any row under **Compare rules and supply pressures** to trace what backs each credit, how public and supplier retirement work and how much remains outstanding. Compare [the three ownership arrangements](PROSPERITY.md) or choose another condition. All 91 conditions run under ten population paths. **Full national study** opens `full.html` with programme tables, research and price controls. The build uses four workers by default. Use `--jobs 1` to reduce parallelism. If you downloaded the comparison, unzip it and open `index.html`.

Open `national/output/iraq/create.html` to explore **What Iraq can create next**. [Follow three teams](VENTURES.md) from local demand to overseas orders, new products and open research. Compare the household outcome with no pilots, no reinvestment, no renewals or no customers.

## Can families actually use the essentials?

Choose **Iraqi service equipment** to follow equipment for 94 services through qualification, Iraqi production and the remaining FX bill. Compare [automation, domestic sourcing and shorter shifts](../docs/iraq-service-equipment.md). Use `python3 -B national --economy --terms docs/data/iraq-service-time-off.json` for the case where staff take half the routine time saved on additional care.

Choose **Physical provision** to test new housing, peak water and electricity needs, grid replacement and additional paid care against the same national ledger. [Compare year-by-year outcomes and costs](../docs/iraq-provision.md). The household basket is checked separately from the delivery of essential services. Unknown access stays unknown.

## Can the basket be covered from the start?

Select **Basket first** or **First claim on Iraqi production** and set the year to 2027. Check months short, unfilled wallet orders, invoice payroll and the foreign equipment account against Plan 054. The [transition comparison](../docs/transition-income.md) tests earlier access to essentials alongside investment, take-up of private shifts and foreign borrowing.

The [national sector guide](../SECTOR_GUIDE.md#iraqs-economy-on-one-page) follows Basket First from household orders through procurement and export receipts. Edit the [page template](iraq/planning/sectors.md.in) or [market proposals](iraq/planning/markets.csv), then run `python3 -B scripts/sector_guide.py` from the repository root. Run it with `--check` to verify the national record tables, financing chart and annual invoice and export registers against a fresh settlement.

Open the [scenario reader](../docs/iraq-scenarios.html) locally and move the investment year slider. For each feedback scenario, it shows the shortfall the model saw, the cost and potential benefit of expanding capacity, the extra work paid for and the new shortfall. Rebuild it with `python3 -B scripts/review_stresses.py`. The [method](SETTLEMENT.md#how-the-plan-responds-to-shortages) explains the inputs and limitations.

## Which budget improves everyday life?

[Open the interactive comparison](../docs/iraq-wellbeing.html) locally. Sort 168 alternatives across 24 years, inspect any year against the earlier technology plan and download the inputs to rerun it with `--economy --terms`. The [policy review](../docs/iraq-wellbeing.md) covers FX, time, paid and voluntary services, material orders and the gap between care delivery and care need. Use `from iraq.life import care_terms, replay` and `replay(**care_terms())` from this directory for the featured case.

## Iraqi AI, robotics and human development

Compare **Same plan with slower automation** and **Family income from additional Iraqi deliveries**. Select 2028 and compare **Full equipment tenders from year one** with the eight-year rollout to isolate timing. Inspect service delivery and local operating rights through 2050. The [policy review](../docs/iraq-human-development.md) separates actual orders, simulated service delivery and assumed changes in human outcomes. The [inputs](iraq/life/data/development.json) include the UNDP observation, targets and local procurement terms. Run `python3 -B scripts/human_development.py --check` from the repository root to verify 36 comparisons, annual accounts, the task register, the figure and the table in the national record.

From `national/`, run the earlier technology policy directly in Python.

```python
from iraq.life import development_terms, replay

terms = development_terms()
run = replay(**terms)
last = run["national"][-1]
print(last["managed_share"], last["hdi_income_only"], last["hdi_conditional"])
```

## Family income from Iraqi deliveries

Select **Family income from additional Iraqi deliveries** under **Economic conditions**. Compare 2028, 2032, 2044 and 2050 with **Competitive exports and domestic self-sufficiency**. Both the [monthly wallet records](../docs/data/iraq-family-wallets.csv) and [annual comparison](../docs/data/iraq-family-income.csv) use the same national settlement. Run `python3 -B scripts/family_income.py --check` at the repository root to reproduce the [investment screen and demand tests](../docs/iraq-family-income.md). To replay Shared prosperity, use `--terms national/iraq/life/prosperity.json`.

## Plan annual production and services

Run `python3 -B scripts/industrial_plan.py` from the repository root and open `national/output/industrial-plan.html`. This workbook uses Shared prosperity for the earlier industrial comparisons. The [Basket first guide](../SECTOR_GUIDE.md#iraqs-economy-on-one-page) and [invoices](../docs/data/iraq-sector-invoices.csv) follow the opening case. The [delivery plan](../docs/iraq-industrial-plan.md) maps the default annual accounts to local digital IQD purchases and imported equipment, controls and parts. The [first tenders](iraq/planning/launch.csv) and [annual decisions](iraq/planning/calendar.csv) are proposed allocations within those totals. This reporting step leaves the national settlement unchanged.

Open **Visitor economy** in the same reader for the [tourism and export programme](../docs/iraq-visitor-economy.md). Choose a year, a route or a product. The two investment offers use the earlier construction calendar. The [full set of comparisons](../docs/data/iraq-service-comparison.csv) includes the current calendar and adverse conditions. The larger investment offer is also available as **Iraqi products, culture and visitor routes** in the national comparison. Its [assumptions](iraq/life/data/visitor_economy.json) cover destination limits, costs, selling effort and investment priority.

Open **Competition** to compare the [domestic supplier and export rules](../docs/iraq-competitive-investment.md). Select **Competitive exports and domestic self-sufficiency** in the national reader. The 20% domestic allowance can be changed independently of export parity. The [input file](iraq/life/data/competition.json) contains product groups, regional opportunities and the unit costs of named domestic bids.

From `national/`, run a separate national case with any tested allowance. The following example sets it to 10%.

```python
from iraq.life import competitive_terms, replay

run = replay(**competitive_terms(allowance_pct=10))
print(run["national"][-1]["annual_household_use_per_resident_usd"])
print(run["programme_domestic_bids"][-1])
```

To verify the schedules, run `python3 -B scripts/industrial_plan.py --check` and run `python3 -B -m unittest test_planning test_visitors test_competition` from `national/`. With Playwright and Chromium installed, run `node scripts/check_industrial_plan.cjs` from the root for the interactive views.

Open **Shared prosperity** in the annual reader to change the comparison and select a year. The [staged resident payment](PROSPERITY.md#how-the-staged-case-works) tests a rise from 14% to 35%, repeat orders for local services and the point at which Iraqi suppliers could invest abroad. [Compare nine runs by year](../docs/data/iraq-resident-demand.csv) or run `python3 -B scripts/resident_demand.py --check` to verify the results.

## Compare domestic consumption with foreign cash

Choose **Imports & credit** in the reader. Select Shared prosperity to follow the [full FX cash flow](../NATIONAL_RECORD.md#annual-fx-cash-flow) and [repayment schedule](../NATIONAL_RECORD.md#loan-repayments-and-cash-after-debt). Select **Test bridge credit** for the earlier imported equipment case. Compare local purchases, earnings after export costs, the timing of machinery imports and repayments. The [construction comparison](FOREIGN_EXCHANGE.md) explains the loan terms and stress cases. Run `python3 -B national --economy --terms national/iraq/life/hybrid.json --out national/output/credit-run` to export separate monthly IQD and foreign cash statements.

Use **What can Iraqi suppliers make?** to compare [domestic machinery production](SOURCING.md) with buying the finished equipment abroad. Select a year and a population path to see how much still goes to raw materials, specialist parts and foreign selling costs. Each pair has the same automation planning rule and loan terms.

The [optional free city](FREE_CITY.md) adds a foreign-funded airport, homes and businesses to the six-month loan case. Compare new construction with recurring overseas sales and trace receipts to Iraqi builders, growers and service companies. Its [annual comparisons](../docs/data/iraq-free-city.csv) include seasonal water shortages and weak demand.

## Read a household statement first

1. In **Full national study** → **Life & production** compare 2030 with 2050. Read the illustrative entitlement, the credit actually paid and the remaining need. The four-person example uses national averages. Compare the worst group and the number of residents whose service access remains unknown.
2. Select **National automation** to test how much of the household basket can be delivered. Compare the 100,000 IQD example, the investment response, fixed prices, supplier redemption, savings withdrawals and tight supply. Compare monthly IQD with the same payment at opening prices. Change **Economic conditions** to continuation, the 2027 oil stop, a 2040 stop with and without customer losses, or the strict import rule. Trace each change through the same case’s investment, foreign balances, missed payments and activity queues. Keep the population fixed to isolate the change.
3. In **Iraq programmes**, compare seven allocations, ten futures, two service rules and two ownership shares. All 280 paths use the same 2027–2050 horizon and births falling 1% annually. Continuation has no new income promise. Changing ownership changes claims on programme assets and newly commissioned export lines. A claim can yield zero cash.
4. **Research · Working time** opens a [separate experiment](PURPOSE.md) with 100 imaginary residents. It tests the 20% working-hours premise independently of the national settlement.

## Supplying households and winning repeat orders

Choose **Explore the combined plan** in `index.html`. Select a population, move the year and compare the investment rows. The first six rows show how domestic orders, supplier investments, machinery imports and paid customer support interact. The other five test savings withdrawals, delivery problems and overseas competition. [Read the results and limitations](PROSPERITY.md#supplying-households-and-winning-repeat-orders). **Download selected terms** reproduces any row using the command below.

## Compare investment with living costs

From the repository root, run

```sh
python3 -B national/compare_investment.py --out national/output/investment.csv --html national/output/investment.html
```

Open the HTML file to compare all 66 settings of the existing export allocation control. Each setting runs the national model with cost-of-living orders under four conditions. Move the year slider, test savings withdrawals or tight supply and download any path’s terms. The [results and limitations](PROSPERITY.md#what-if-more-investment-stays-at-home) explain why complete monthly coverage can precede full delivery.

## Reproduce a path

`python3 -B national --economy --protect-basics --out /tmp/iraq-protected` starts with [Iraqi service equipment](../docs/data/iraq-service-equipment-terms.json). Supplying `--terms` instead starts with those exact inputs, including [ordinary Basket first](../docs/data/transition-terms.json). If they fall short it replays financing and spending alternatives. Inspect `security.json` for missed groups, public bills, repayment, exposure before new FX receipts, physical shortages and unknown joint access. The command fails if no completed offer sustains the basket and settles bills and bridge loans. Exposure alone is reported separately. The chosen inputs are in `terms.json`. Omit `--protect-basics` for an unchanged replay of the submitted terms.

Use **Download selected terms** and pass the file to `--economy --terms`. Use a fresh directory for each export.

```sh
python3 -B national --economy --year 2030 --out national/output/basket-first
python3 -B national --economy --terms iraq-terms.json --out national/output/selected
python3 -B national --population recent --plan production --future oil-price --ownership 0.7
python3 -B national --economy --terms national/iraq/life/example.json
```

The first command exports 288 monthly settlements for [Basket first](../docs/data/transition-terms.json). The [earlier supplier terms](iraq/life/sourcing.json) remain available for comparison. Supply [productivity.json](iraq/life/productivity.json) for automation and services alone. Supply [transition.json](iraq/life/transition.json) with `--terms` to replay the 100,000 IQD comparison. An explicit file replaces the opening assumptions. Other programme plans retain their own rules. Read `uses.csv` for additional orders, available supply, settled issue and shortages in each category. Read `programme_statements.csv` for IQD per person, `programme_transactions.csv` for counterparties and `programme_monthly.csv` for issuer, Treasury, supply and external balances. Follow the totals to `national.csv` and `programme_annual.csv`. The full build records all ten categories in `household_orders.csv` and identifies each statement series in `settlements.csv` by population, experiment, year and month. Display inflation affects only the dollar views.

## Current checks and historical replay

From the repository root, test the current national modules and standalone installation with

```sh
(cd national && python3 -B -m unittest test_*.py)
python3 -B scripts/worker_transition.py --check
python3 -B scripts/check_links.py
python3 -B scripts/standalone.py
```

Use `python3 -B national --programme-study --plan integrated --year 2051` to reproduce the older, independent programme assumptions. The optional `--rail 2032` order belongs to that study. The original annual planning calculation remains available through `iraq.life.trajectory`. Only that annual calculation uses `recycle` and `stockRate`. The monthly model warns if a terms file changes either setting. The starting comparison is `transition`. The old identifier `default` still replays buyer default and an oil stop in 2040.

For the historical snapshot tests, [restore the reviewed Git revision](../archive/README.md#restore-the-source-and-outputs) once. The launcher verifies the restored tree and runs the suite there.

```sh
python3 -B scripts/evidence.py bundle
python3 -B scripts/evidence.py restore
python3 -B national archive unittest
```

After restoration only the last command is needed. Historical output files stay under `.releases/`. The active simulation never requires them.
