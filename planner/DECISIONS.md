# What should Iraq change when the plan falls short?

[Open the government roadmap](https://modernecotech.github.io/cylinder_seal/#government) · [First five years](opening/README.md) · [Annual actions and sources](GOVERNMENT.md) · [Implementation](src/decisions.rs)

**Start with the first missed delivery.** A national order can clear even when a family has no usable home or a local service has no staff. Check the physical shortage, the account that would pay for the remedy and the other work that would have to wait.

1. For the original **Immediate responses** comparison, pick a national plan. Open **Government roadmap** and find **Compare sixteen responses**. Select one condition and run the comparison. The browser works locally.
2. Compare **Starting rules** with one response. Toggle Inputs, Works, Automation and Supplier switch separately or together. Open **Inspect all sixteen combinations** to compare borrowing and debt. Each row covers all of Iraq for January 2027 through December 2050. Each condition is held constant across the sixteen rows.
3. Select the year of the first shortfall. Read **Next decisions** for the proposed owner, amount, unit and action. Compare **Residents**, **Trade and technology**, **Public finance** and **Wellbeing**. Check **Local records** for evidence about delivery and access.
4. **Compare all years** saves 384 annual rows as CSV. **Download decisions** saves the submitted register, assumptions, results, trade lines, action lists and remaining loan schedules as JSON. **Apply across the planner** replays the selected case in the full accounts. Reset before testing a different condition against the original plan.

## Protect basic orders

Open **Government roadmap → Protect basic orders → Lower oil and no bridge → Compare sixteen responses**. The calendar opens with all four alternatives selected. Click any combination to isolate changes. Each trial reruns all 288 months for the whole population. The original comparison is still available under **Immediate responses**.

**The strongest result depends on household choice.** In plan 991487, all four changes together cover the basic order in every month of the lower-oil, no-bridge run. Keeping the original import preference while making the other three changes leaves 144 missed months. This finding calls for checking what people would actually buy and what Iraqi suppliers could deliver. It cannot justify restricting purchases.

| Code to add | Alternative used for this test | What to measure before acting |
| ---: | --- | --- |
| 1 | Households switch 25% of unfilled optional local requests to imports, down from 85%. | Ask what people chose, what went unfilled and why. Compare prices, substitutes, delivery delays and repeat purchases. There is no automatic future delivery. Explicit requests for imports and the basic order keep their own rules. |
| 2 | Start the revised investment allocation in 2031 instead of 2034. | Obtain contractor dates, staffing, equipment receipts and time to opening. An earlier allocation cannot open an unfinished site. |
| 4 | Allocate half of the remaining pool to sites, compared with 60% during shortages and 95% otherwise. | Power, automation and tooling have prior claims. Track productive capacity alongside homes, repairs, schools and services displaced by reallocating the balance. |
| 8 | Switch Iraqi suppliers to household priority in the opening plan. | Check actual deliveries and the cost of imported inputs. Local alternatives can enter the additional order after wallet purchases clear. Verify which other orders move later. |

The year and percentages are editable hypotheses. They do not change the underlying plan until applied. Code 0 retains the starting rules, including any active immediate responses. The selected shock and any additional supplier, buyer or power tests apply to **both** sides of the comparison.

### What could break the result?

The first five cases below use the same lower oil path without either model bridge. **Recovery** uses the plan’s supplier assumptions. **Parts** changes the imported input factor from zero to 2% on the remaining foreign share of domestic orders, scaled by the import price. **Buyers** removes new customer orders. **Power** requires qualifying projects for new electricity capacity. **Stack** applies all three changes. **Selected** shows the same four alternatives without the oil or credit shock. None of the percentages measures observed household behaviour.

| Case | Code | Basic gaps, months | Wider gaps, months | Unpaid bills, months | Unfunded basic inputs, million 2024 USD over 24 years | Homes missing, December 2050 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| recovery | 0 | 144 | 288 | 229 | 803,454 | 12,798,156 |
| recovery | 1 | 38 | 288 | 60 | 39,744 | 6,901,029 |
| recovery | 7 | 27 | 288 | 38 | 5,518 | 6,274,079 |
| recovery | 9 | 33 | 288 | 48 | 31,961 | 5,173,323 |
| recovery | 13 | 18 | 288 | 32 | 2,066 | 3,690,990 |
| recovery | 14 | 144 | 288 | 237 | 802,383 | 12,804,951 |
| recovery | 15 | 0 | 279 | 34 | 0 | 2,569,074 |
| parts | 15 | 36 | 288 | 68 | 32,569 | 8,019,052 |
| buyers | 15 | 0 | 288 | 35 | 0 | 3,568,166 |
| power | 15 | 56 | 288 | 50 | 59,645 | 8,835,248 |
| stack | 15 | 63 | 288 | 73 | 101,182 | 9,163,676 |
| selected | 15 | 0 | 132 | 0 | 0 | 0 |

In recovery 15, arrears begin in **April 2027**. Wider gaps persist in 279 months. December 2050 closes with about **$227 million** of national FX at 2024 prices. In the combined supplier, buyer and power test the basic order first fails in **May 2045**. An unfunded input total sums missed bills across a changing economy. A proposed loan needs a new run with dated draws, service and repayment.

### What government should do first

1. **Before the first order**, Planning and governorates publish available quantities, prices, delivery times and minimum needs by district. Keep paid work optional. Check requests separately from receipts and give residents a way to report a missed delivery.
2. **At each monthly close**, Finance and the central bank reconcile FX already committed to equipment, maintenance, household inputs and repayments. Publish arrears by creditor and worker claims separately. Check the following month’s parts and staffing before authorising expansion. Reprice any bridge using signed releases alone.
3. **Before moving a construction budget**, Housing, utilities and Industry compare the same customers, population and oil path. Inspect the homes and services that would be delayed. Publish an alternative financed schedule with owners, crews and connections.
4. **When a test fails**, select the affected year and open **Next decisions**. Inspect unpaid bills, short services, operator upkeep and missing inputs. Retender locally, change suppliers or obtain dated financing, then replay the whole plan and inspect the effects in other years. Publish the unresolved gaps as well.

Project operators now share the FX available after capital invoices and grid financing, including net scheduled crude and inherited export receipts. A shortfall reduces activity and leaves deferred upkeep. Stations and automation cannot spend the same committed reserves again. The balance earmarked for later instalments stays in closing FX until payment. A fully supplied local basket creates no residual invoice from rounding. The **Public finance** tab shows project operating imports separately from deferred upkeep.

The release check covers 96 additional national runs across these six comparisons. For a native replay use the following commands in `planner/` after the release build.

```sh
printf '%s\n' '{"stress":"combined","continuity":{"import_fallback":0.25,"works_from":2031,"works_share":0.5}}' > continuity.json
target/release/cylinder-plan decide continuity-results.json --id 991487 --study continuity.json
```

To reproduce **stack**, add `"domestic_inputs_share":0.02`, `"no_new_buyers":true` and `"documented_power":true` to the continuity object. The CSV reports shares in basis points, with 10,000 equal to 100%. JSON includes the complete assumptions.

## What changes in the immediate response comparison?

The four responses can operate together. The number in the file is the sum of their codes. Code 0 keeps the active plan’s supplier priority and turns the other three responses off. All trials use the same dated inputs. There is no bonus for adopting a policy.

| Code | Response | What changes and what can fail |
| --- | --- | --- |
| 1 | Inputs | Hold back available FX for next month using this month’s protected input bill. It stays in the cash balance. It can displace optional imports and investment. It cannot settle a claim twice. |
| 2 | Works | Return the value of last year’s unpaid site requests to the next allocation of flexible construction spending. An award still needs funding, people, connections and time. Check which other projects move later. |
| 4 | Automation | Where missing staff prevented production, reopen the unpaid part of the AI and robotics bid up to the value of the output at risk. Actual installation still draws on the same local budget, foreign equipment and installation hours. Earnings never arise from the bid itself. |
| 8 | Supplier switch | Reverse the chosen priority for Iraqi suppliers filling household orders. This also changes requests for Iraqi alternatives to ordinary imports. Only additional deliveries can qualify for new digital IQD. Include the imported inputs when measuring FX saved. |

A **basic miss** occurs when the protected order cannot secure all its foreign inputs and necessary finished imports. The **wider test** also checks housing, essential electricity, water for households, production and farming, support services and public service funding. A month can fail several tests. Count it once within each test and keep the columns separate. The domestic quantity check covers only goods with a physical standard. None of these tests can establish individual access.

An **arrears month** has overdue bridge service, Treasury arrears or outstanding worker claims. Claims may overlap. The peak field is the largest single outstanding balance across those accounts, expressed in USD equivalent. The emergency facility pays for shortfalls in protected inputs. It cannot supply a missing home or an absent clinician.

### Reproducible results for the ambitious plan

These results are conditional on plan 991487, its assumed demand and the public inputs. The example below selects rows from 112 nationwide runs. Each scenario includes all 288 months and all 18 reporting areas in the model. These are projected outcomes. No official borrowing approval or customer commitment is implied.

**National totals over 2027–2050**. Amounts are millions of 2024 USD. Draws accumulate across years. Principal is the amount outstanding in December 2050. Debt service may also include overdue interest.

| Condition | Response code | Basic misses, months | Wider misses, months | Arrears, months | Equipment draws | Emergency draws | Closing principal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| selected | 0 | 0 | 130 | 0 | 184,793 | 0 | 0 |
| selected | 2 | 0 | 133 | 0 | 187,634 | 0 | 0 |
| selected | 8 | 0 | 130 | 0 | 184,795 | 0 | 0 |
| oil | 0 | 0 | 288 | 152 | 197,966 | 138,172 | 138,172 |
| oil | 1 | 0 | 288 | 147 | 197,966 | 126,727 | 126,727 |
| unfinanced | 0 | 0 | 157 | 0 | 0 | 0 | 0 |
| combined | 0 | 144 | 288 | 229 | 0 | 0 | 0 |
| combined | 1 | 141 | 288 | 229 | 0 | 0 | 0 |
| projects | 0 | 0 | 288 | 22 | 189,539 | 12,675 | 12,675 |
| buyers | 0 | 0 | 273 | 0 | 184,704 | 0 | 0 |
| buyers | 8 | 0 | 271 | 0 | 184,705 | 0 | 0 |
| no_earmark | 0 | 0 | 288 | 67 | 173,770 | 52,311 | 52,311 |
| no_earmark | 4 | 0 | 277 | 0 | 165,348 | 0 | 0 |

**What reaches a resident?** In the selected conditions, annual household purchases per resident in 2050 are $79,629 with starting rules, $72,247 with Works and $79,976 with the supplier switch, at 2024 prices. These totals include ordinary spending. For the unconditional share, open **Residents** and read the monthly basic domestic order and direct services separately from the common dividend and extra orders.

**What should be investigated first?**

- **Construction.** Works reduces the sum of December housing shortages from 6,867,795 to 6,555,674 home-years. It also leaves three more months with wider gaps. One missing home counted in two years contributes two home-years. Inspect the displaced investments before recommending a transfer.
- **Import resilience.** With lower oil and no bridge, Inputs moves the first basic miss from January to April 2039. Unfunded protected imports still total $801,823 million over the horizon. This is the sum of missed bills in a deteriorating economy. It cannot be used as a loan quotation. Rerun any alternative with revised physical orders, confirmed supply and a repayment path.
- **Machines and people.** Automation makes no difference to the headline measures under the selected assumptions. With the standing automation allocation removed, the response reduces years with lost output from unfilled work from 21 to 10. Wider gaps persist for 277 months. Inspect equipment spending, retained pay, service availability and local maintenance before pursuing that option.
- **Markets.** Without new customer orders both supplier priorities cover basic orders. Switching priority reduces wider gaps from 273 to 271 months. Earlier runs incorrectly cancelled fully supplied orders when rounding created a tiny import bill at zero FX. A domestic purchase can save foreign currency when local production replaces a more costly import. Only collected foreign sales earn export receipts.

The **oil** stress applies the [recorded first-half 2026 to 2025 crude export value ratio](opening/records.json) to the plan’s oil volume fraction throughout the run. This sensitivity changes physical supply too. **Unfinanced** closes both model bridge facilities. **Combined** here means lower oil and both facilities closed, equivalent to the opening study’s **oil_no_loans**. The opening study uses **combined** for a different bundle including housing and power changes. **Projects** requires qualifying records for new grid starts. **Buyers** removes new orders, leaving any existing and separately modelled receipts. **No_earmark** sets the standing automation allocation to zero. **Selected** retains the current assumptions.

### How to decide without a single score

The comparison marks a response **Outperformed** only when a peer improves at least one measure and worsens none within numerical precision. **Trade-off** includes ties. Check every row for failures, including the ones with that label.

- Minimise months of basic, wider, domestic quantity and arrears gaps. Compare emergency draws, unfunded essential inputs, the peak unpaid balance and closing principal.
- Minimise cumulative December housing shortages, undelivered electricity and unmet environmental flows.
- Compare cumulative annual purchases per resident, monthly real basic provision plus direct services, healthy years, completed learning and trade balance including oil. Higher values are preferred in this comparison.
- Review each wellbeing measure against its own 2027 level and against the starting rules in the selected year. Only indicators with an explicit preferred direction count toward improved, unchanged and worsened. Show work hours, international relationships and additional outcomes separately. Lower paid hours cannot establish free choice. Unknown happiness or freedom remains unknown.

## How government could use this each month

| When | Proposed lead | Public decision and evidence |
| --- | --- | --- |
| Before orders open | Local authorities and service providers | Reconcile residents, local prices, physical requirements, existing stocks, repairs, waiting lists and refused service. Keep food, housing assistance, medicines and existing rights available through accessible routes. |
| Before tender | Planning and line ministries | Identify the smallest physical gap. Compare repairs, better use of existing capacity, changed service design, purchases and new construction. Obtain unit costs, quality tests, crews, maintenance, land, grid and water requirements. |
| Before committing funds | Finance and spending authorities | Match monthly local IQD and FX bills to distinct funding sources. Include imported equipment, recurring parts, debt service and supplier payment dates. Simulate late collections and failure of unconfirmed loans. |
| At delivery | Contract owner and independent inspector | Attach the receipt once, check the operating asset and all dependencies, confirm users can obtain the service. Record the household order separately from any dividend or paid employment. |
| After settlement | Auditor, local representatives and responsible ministry | Publish shortages and disputed claims. Record the remedy, owner and due date. Reprice or replace a failed method. Seek approval for additional resources if the improvement outweighs the service being displaced. Rerun from updated records. |

## Supply dated information

The public build ships with no invented local returns. Download the blank JSON register in the roadmap. Enter **public aggregate data only**. A file is read in the browser, and the downloaded decision report includes its contents. The software checks consistency and arithmetic. It cannot authenticate a source, prove consent or verify that a supplier performed.

**The following rules affect all sixteen national calculations.** They sit inside the register’s `rules` object.

| Field | Required content | Treatment |
| --- | --- | --- |
| `standards` | Array of `from` year, `category`, `unit`, `monthly_units` per resident, `unit_usd` at 2024 prices, `source` | Use the exact purchasing category from `comparison.register.categories` in a saved browser report. The latest effective standard applies to that line. Keep its physical unit consistent. The public data supply only food and clothing minima. |
| `care_orders` | Object keyed by year, then by [activity ID](../national/society/activities.csv) in the care family, with `units` for the whole country that year, `unit` and `source` | Spread the recorded annual order across twelve months. Replace that activity’s assumed workload. Staff bids cover only unmet units. The assumptions for all other lines remain visible. |
| `releases` | Array of `year`, `month`, `equipment_m`, `essentials_m`, unique `reference` | Amounts are millions of 2024 USD authorised for that month and purpose. Unused authorisations expire. The underlying facility terms still apply. An empty list forbids draws. Omission or null keeps the scenario financing assumptions. |

The calculation retains principal, interest and missed service by month. The closing schedule shows future payments by draw assuming past-due amounts clear at the end of 2050. Each row uses the contract’s remaining instalments and interest on outstanding principal. Arrears already included in the principal balance must not be added again. Repayment after 2050 remains a conditional schedule.

**The following arrays are for appraisal and monitoring.** They do not post capacity, revenue or extra funding to the national accounts. Use the existing power project and buyer evidence inputs for those production checks. An asset register alone cannot establish an economically feasible operating plan.

| Array | Fields and units |
| --- | --- |
| `assets` | Stable `id`, `area` from the report’s `area_ids`, `category`, `unit`, `quantity`, `year`, `month`, `source`, `stage`. Use observed, proposed, contracted, funded, building, commissioned, operating or retired. The latest report per ID at year end replaces earlier stock. |
| `outcomes` | `year`, `area`, `measure`, `definition`, `eligible`, `reached`, `unknown`, `source`. Use whole counts with a common definition. Supply the complete denominator including people with unknown status. The national percentage stays blank unless every area reports the same definition with no unknowns and a positive total. Completeness of the underlying denominator still needs verification. |
| `projects` | Unique `id`, `asset_id`, `purpose`, `owner`, `output`, `unit`, `required` quantity, `due` as YYYYMM and `depends_on` as an array of other project IDs. One project per asset. |
| `funding` | `source_id`, unique `reference`, `purpose`, `date` as YYYYMM, `iqd_m`, `usd_m`. Use millions of the named currency at a consistent price basis. Link releases to the same restricted source. |
| `invoices` | Unique `id`, `project`, `date` as YYYYMM, `source_id`, `local_capital_m`, `local_running_m` in million IQD, `fx_capital_m`, `fx_running_m`, `principal_m`, `interest_fees_m` in million USD, `accepted` quantity and a unique `receipt` for positive delivery. |

All projects sharing a funding source draw on the same two balances. A later receipt cannot erase an earlier shortfall. A package requires funded invoices, dependencies due and ready in time, accepted output and a reported operating asset by the due month. A missed date on a shared source flags all its packages for reconciliation.

## Run and verify

From the planner directory, choose new output filenames. The desktop study file wraps a bare register inside `register` and accepts the condition key in `stress`. The browser file input expects the bare register. The desktop result contains `trials` and the checked register summary. Retain the input file alongside it.

```sh
cargo build --locked --release
target/release/cylinder-plan decide decisions.json --id 991487
printf '%s\n' '{"stress":"combined"}' > lower-oil-no-bridge.json
target/release/cylinder-plan decide combined.json --study lower-oil-no-bridge.json
cargo test --locked --release
bash web/build.sh
node web/check-decisions.mjs --native --csv target/decisions.csv
```

The last command writes a combined 4,992-row file. It contains 112 immediate responses and 96 continuity runs for the ambitious plan, each covering 24 years. Names beginning with `continuity_` use the alternative comparison above. The individual browser download covers only the comparison currently selected.

The native command also accepts a saved national grid with `--grid`. Each trial includes the exact grid for replay. The CSV uses rounded whole units with `m` for millions and `bn` for billions, annual flows and December balances. Use JSON for reconciliation before rounding. The [large search](README.md) remains a separate exercise over 1,048,576 national plans. The decision comparison tests sixteen responses per condition on the chosen plan. It makes no claim to have exhausted every possible policy.
