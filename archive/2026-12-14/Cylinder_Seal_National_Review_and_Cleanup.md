# Cylinder Seal | Iraq’s national economy and the repository cleanup

**Decision paper and implementation plan · 14 December 2026**  
[Reviewed main at f4376925](https://github.com/modernecotech/cylinder_seal/tree/f4376925d6002bf2d4565d8aedbe00172aaae615) · [Current national engine](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/model.py) · [Latest provision study](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/README.md)

## The decision

**Give Cylinder Seal one primary question. What standard of life can Iraq sustain for its entire population, what prevents it from doing better, and which assets should it restore, create or acquire next?**

The project has a national accounting engine. Keep it. Its current choice of investments is much narrower than the economy it accounts for. The first change is to let a nationwide shortfall determine which options enter the comparison. An individual business, a particular technology, a named repository and a change in employment are possible contributors to an answer.

An Iraqi household should benefit from an improvement even if nobody in it worked for the organisation that made the improvement. A business should gain access to cheaper, more reliable inputs even if it took no part in developing them. Future residents should inherit the capability to renew the improved system. Those are separate claims that can be specified, financed and tested.

**Recommended order.** Freeze the published evidence. Separate research outputs from maintained code. Establish an independent opening state for Iraq. Connect real provision and external settlement. Put one national comparison at the front. Then retire displaced code and isolate the payment prototypes. Keep each move reversible.

## 1. What the current code actually does

The [latest commit](https://github.com/modernecotech/cylinder_seal/tree/f4376925d6002bf2d4565d8aedbe00172aaae615) added a useful way to ask what a person could access independently of wages. Its [opening page](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/README.md#L1-L17) leads with a fixed-output automation experiment and a local repair example. The national comparison remains a separate route.

| Layer | Verified behaviour | Disposition |
| --- | --- | --- |
| [National simulation](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/model.py#L306-L405) | Annual decisions and monthly settlement for 2027–2051. Each run produces 300 national months and 450 area-year records across 18 study areas. | Keep the accounts, identities, regional reconciliation and resource checks. Make the population and existing assets the starting state. |
| [Development scenarios](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/__init__.py#L43-L65) | Thirteen plans and three published futures. The presence of an owner activates both a public programme and the seven-business portfolio. | Separate the investment set, public programme, technology, service commitment, financing and beneficial ownership. Require a comparison changing one assumption at a time. |
| [National provision view](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/__init__.py#L35-L83) | Reads 375 already-settled observations for five plans. Credits a funded-service proxy and eligible cash toward an assumed $2,000 annual basket. | Retain the double-counting and eligibility checks. Show what the proxy measures. Put actual service demand and delivery into the simulation before settlement. |
| [Fixed-output economy](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/economy.py) and [design](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/design.json) | A separate population of 2,000, with 1,000 producers and 6,000 bundles. Production repeats while capital ownership changes. | Retain as a mechanism test. Exclude these figures from national results. |
| [Fiscal, water and workshop illustrations](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/constraints.py) | Independent calculations. A supplied power allowance limits desalination, but the calculation does not bid for electricity in the national dispatch. | Keep small cases as regression fixtures. Charge selected water assets, imported equipment, power, brine management and replacement to the national accounts. |
| [Trading model](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/engine/development/markets.py#L31-L47) | A rival price stays fixed, half of a unit-cost change passes through to prices and an assumed formula assigns market share. | Keep the old rule for reproduction. Introduce dated alternatives, qualification, real orders and an improving competitor. |
| [Rust analytics](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/crates/cs-analytics/APPRAISAL.md), payment infrastructure and apps | They perform separate analytical or operating tasks. Python settles the national accounts without requiring a wallet or the dashboard. | Retain useful capabilities behind explicit boundaries. Prevent a second source of national totals. |

The [research principles](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/docs/economic-principles-and-development-plan.md#L28-L51) already recognise the difference between an entitlement and a delivered service. The implementation gap is that changing the provision report cannot change what Iraq builds, buys, imports or delivers.

### The national baseline still includes a proposed project

All 78 paths I ran contain the same proposed Baghdad rail schedule. It reserves approximately $17.532bn of capital over 2027–2038 and 978.28 GWh per year from 2039. The [snapshot selector](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/sync_inputs.py#L44-L58), [validation](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/model.py#L173-L208), [investment headroom](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/engine/profiles.py#L51-L58) and [tests](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/test_national.py#L37-L46) enforce parts of that assumption.

Do not zero a rail column in isolation. The integrated city row also carries public cash, municipal output, hosting and other commitments. Build a reconciled city account for existing activity. Record the unverified remainder explicitly. Retain a historical replay with the original proposal. In the independent continuation, remove the candidate’s capital, operating, renewal, power and capacity claims together and let the allocation rules decide what happens to released resources. Avoid claiming the entire capital sum as a reduction in debt.

## 2. National stress tests performed for this review

I executed the existing national engine for every plan, with its full population path and 18-area accounting, without scaling up a district or an enterprise. Three published futures and three additional sustained sensitivities give **78 paths, 1,950 annual results, 23,400 national monthly records and 35,100 area-year records**. The accompanying offline report compares all paths and exports the selected time series.

The additional tests hold the reference market assumptions fixed. From 2030 through 2051 the oil factor is 0.80, the renewable water factor is 0.75, or both apply. These are deliberately chosen stresses. The [existing shock](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/assumptions.json) instead restores its oil and inflow factors in 2036. The [oil driver](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/inputs/drivers.json) moves public receipts and crude sales together. Price, export volume and route closure need separate treatment in the next model.

### Results for the existing Continuation plan

| Conditions | First unmet external financing need | 2051 closing external gap | 2051 annual water shortfall | 2051 annual electricity shortfall |
| --- | --- | ---: | ---: | ---: |
| Published reference | None through 2051 | $0 | 2.12 km³ | 79.78 TWh |
| Oil factor down 20% | June 2038 | $189.24bn | 2.12 km³ | 79.78 TWh |
| Renewable water down 25% | None through 2051 | $0 | 4.67 km³ | 79.78 TWh |
| Both sustained | May 2038 | $191.48bn | 4.67 km³ | 79.78 TWh |

Under both shocks all 13 plans first require additional external financing **between May and November 2038**. Their 2051 closing gaps range from $170.31bn to $191.48bn. The [finance calculation](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/finance.py#L288-L310) carries an uncovered balance into the next month as required trade credit. It can still book imports. The gap is a stock at a specified date. It is neither an annual import bill nor a prediction of an Iraqi default.

**The scale problem is visible in exports.** In the combined stress, 2051 exports across all plans range from $91.620bn to $91.649bn. The entire spread is about $28.8m. The imposed change in annual crude sales is $19.68bn against reference, about 680 times the spread. This is a comparison of magnitudes. It excludes differences in import savings and financing. It shows how little room these particular scenarios give the export side to respond.

**A new asset strategy must be capable of changing those outcomes.** For example, the 2051 water shortfall varies by less than 0.001 km³ across the combined-stress plans, while the quantity of unserved electricity varies by less than 0.04 TWh. A change in how gains are shared can still be important. It cannot by itself establish that the available production strategies address the shortages.

The national totals reflect assumptions, aggregated inputs and an incomplete household income bridge. They describe the behaviour of this commit. The difference between the spending target and payments is distinct from arrears. A service access index cannot identify the proportion of households receiving every essential. The regional reports distribute parts of the national result. They do not prove local physical deliverability.

### How to reproduce the three additional sensitivities

From the reviewed revision, run the following inside `national/` with Python 3.13. The snippet uses the existing interface and changes inputs in memory. The offline report also includes the original three futures. Monetary values in this snippet are millions of constant model dollars. Water is in million m³ and electricity in GWh.

```python
from copy import deepcopy
from math import fsum
from development import NETWORK, integrated

spec = deepcopy(NETWORK)
def sustained(value):
    return [[2027, 1], [2029, 1], [2030, value], [2051, value]]

oil = {"oil": sustained(0.80)}
water = {"inflow": sustained(0.75)}
for key, paths in [("oil80", oil), ("dry", water), ("both", oil | water)]:
    spec["futures"][key] = {"name": key, "market": 1, "paths": paths}
    for plan in spec["plans"]:
        run = integrated(plan, key, spec)
        months = run["monthly"]
        assert len(months) == 300 and len(run["regions"]) == 450
        first = next(((m["year"], i % 12 + 1) for i, m in enumerate(months)
                      if m["fx_gap_m"] > 1e-5), None)
        end = run["annual"][-1]
        print(key, plan, first, end["external_gap"], end["exports"],
              end["water_short"], fsum(m["unserved_gwh"] for m in months[-12:]))
```

## 3. The national model to build

### Start with the standard of life Iraq is trying to guarantee

Specify water quality and reliability, nutrition, habitable housing and cooling, care, education, mobility, sanitation, communications and discretionary purchasing power. Define need by population, age, disability, location and season. Record what is unavailable, unaffordable or unreliable. Show national totals and the worst-served groups together. A national average cannot clear a local shortage.

The central question for each year is **how much of the agreed standard can still be delivered, renewed and financed through the next disruption?** Keep physical quantities separate. Water cannot compensate for missing medicine. Report a complete-basket count only when joint household access is observed or credibly modelled. Publish bounds or unknowns where evidence covers separate services only.

### Give people an enforceable claim on improvements

Test a system where residents have two durable rights. One is access to defined provision independent of employment. The other is a non-transferable beneficial interest in future productive assets financed in common. Operators can be public, cooperative or private. Contracts specify who controls use, who can improve designs, what output is reserved, who pays for renewal and what happens at expiry. An ordinary purchase gives no automatic ownership of a supplier.

The mechanism for sharing gains should work even in a fully automated industry.

1. **Improve the asset.** Suppose collective housing improvements reduce peak cooling demand while indoor temperature and access improve. Measure the actual reduction at the feeder and the effect on outages, imports and bills.
2. **Release the resource once.** The same capacity can connect underserved homes, run water treatment or serve a productive customer. Meter the chosen use. Avoid crediting all three simultaneously.
3. **Make the benefit visible.** Users receive a lower charge, wider guaranteed provision or a more dependable service. Residents can choose which improvement to prioritise within resource limits. A published pre-agreed rule prevents an operator from retaining all the gain or losing its entire budget for improving.
4. **Spread the improvement.** Permit independent replication of publicly financed methods. Reward a designer, resident, enterprise or research group when another site demonstrates a net gain. Pay once from a capped, verified saving. Treat the reward as an internal transfer. Preserve commercial incentives for competitive export supply.
5. **Reproduce the capability.** Reserve for maintenance, replacement, ecological recovery, skills and foreign spares before distributing cash. Only realised revenue or reduced payments can fund a monetary dividend. A cheap service remains valuable even if its provider earns no surplus.

A person whose role disappears keeps the same service rights, ownership claim, already-earned awards and access to productive facilities. Test funded transition arrangements and the ability to start ventures. Evaluate AI through its effect on accuracy, service cost, supply, imported licences, control of knowledge, access and purchasing power. Record genuinely scarce skills as delivery constraints. A reduction in labour input is neither the objective nor a source of cash by itself.

### Make the economy capable of changing its industrial structure

| National decision | Alternatives that must compete | Required evidence and output |
| --- | --- | --- |
| Oil, gas and electricity | Recover usable gas, reduce losses, manage cooling demand, add reliable generation, storage and grid capacity, retain financial reserves | Gas available if oil production falls, summer peak, fuel displacement, reliable supply, renewal and net foreign cost |
| Water and food | Repair distribution, reuse suitable water, manage salinity, adjust crops, store food, import water-intensive goods, build desalination where justified | Basin and month, return flows, delivered quality, pumping and treatment energy, disposal, cost, drought survival and farm effects |
| Industry and imports | Eliminate unnecessary demand, maintain, refurbish, standardise, assemble, manufacture, import, stock or diversify sources | Buyer and customs records, technology rights, local supplier dependencies, actual imports avoided net of foreign inputs and capital |
| Export capabilities | Upgrade shared logistics, testing and certification, food processing, engineering, software, tourism, education and other tradable services | Destination-specific bids, accepted quality, lead times, repeat orders, receipts after foreign content and the capability retained |
| Land, public wealth and knowledge | Reuse buildings, unlock equipment, rehabilitate land, invest in research, finance new producers, preserve natural and cultural assets | Title, condition, access, replacement, environmental limits, productivity of common assets and distribution of benefits |
| Distribution and authority | Common output rights, competing service contracts, social ownership, private operation, resident funds and combinations | Service access, discretionary income, voice, appeals, avoidance of capture, incidence of losses and the cost of administration |

Build an Iraqi supply-and-use table linking domestic output, imported intermediates, household and public consumption, investment, exports, losses and inventories by product. Start with observed totals and explicit unexplained balances. Cover the remaining economy even when detailed industries are missing. Replace residuals as evidence improves. A proposed enterprise must displace an existing purchase, supply a verified unmet need or have credible new demand. Prevent double counting with the background account.

For each bottleneck generate competing ways to remove it. Include doing nothing, improving an existing asset and buying abroad. Simulate portfolios jointly through construction, commissioning, operations, failure, replacement and retirement. Calculate the next capability each investment enables. A testing facility is valuable if firms can then sell products, qualify substitutes or repair assets they could not support before.

### Give Iraq a demanding international benchmark

For a qualified foreign offer at price B, desired Iraqi price advantage L and margin M on sales, the maximum Iraqi delivered cost is **B × (1 − L) × (1 − M)**. Refresh B over time. Adjust for life, defects, standards, freight, financing, customs, downtime, support, currency, emissions and reliability. Compare real input use where available. A subsidised price alone cannot establish higher productivity.

Require a second test for Iraq. Compare net foreign receipts, displaced imports, resource use, learning, resilience and the next best use of the assets. Domestic production can be cheaper and still use resources that earn more abroad. Avoid locking a particular percentage advantage into every industry. If strategic supply warrants paying a premium, identify the lost alternative, payer, duration and test for ending support.

When external finance binds, distinguish cash, an actual credit commitment and unpaid demand. A missing shipment must constrain the relevant input, reduce feasible production and feed back into services, exports, public finances and future investment. Keep the current unconstrained calculation as a diagnostic showing how much financing would have been needed.

## 4. The repository audit

The complete Git tree contains **992 tracked file entries and 213,787,234 bytes**. These are uncompressed working-tree file sizes. They do not measure clone size, packed history or upload savings. The inventory gives every path its size, Git blob ID, classification, phase, suggested action, precondition and membership in six source receipts. Actions are recommendations for review.

| Material | Count | Finding and action |
| --- | ---: | --- |
| National result files selected for release packaging | 44 | 178.07 MB, 83.3% of the entire tracked payload. Package, verify and restore these first. |
| Other national result and control candidates | 62 | 14.93 MB. Some are matched references or supply later calculations. Check consumers before moving. |
| Book and rasterised illustrations | 14 | 9.72 MB. The book’s opening still frames the project through digital transactions. Retain the chapters, editable SVGs and builder. Publish the generated book together with its revision. |
| Unclassified images at root | 6 | 2.12 MB. I found no names referenced in the checked text. Inspect external links and provenance before archiving. Keep any useful screenshots with the prototype. |
| Python compatibility modules | 31 | Only 10,239 bytes. Many remain dependencies. Defer removal. |
| Rust workspace | 16 crates | Preserve build relationships and separate operational software from economic modelling. The data-heavy published outputs dominate repository weight. |
| Mobile clients and migrations | 147 mobile files and 39 migrations | Keep schemas, generated interfaces, translations and migration order intact during reorganisation. |

The 44-file release set consists of 11 offline readers, 10 large CSV tables, six Parquet files, six JSON exports and 11 study PDFs. The six JSON exports are five `public.json` files and the transition schedules. The CSVs are six `data/runs.csv` batches and four development outputs. The four categories of release, further candidates, book and images above do not overlap. The CSV has an exact path list. **No extension-wide deletion or ignore rule is appropriate.**

### Where the clutter is structural

- **Several front doors.** Root documentation now opens on provision. [The national command](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/__main__.py) defaults to development and sends other argument forms to choices. Eleven earlier READMEs still label `../transition/` the current comparison, including [choices](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/choices/README.md). The [development guide](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/DEVELOPMENT_GUIDE.md) begins with a database-backed dashboard. These routes should identify their scope unambiguously.
- **Frozen results depend on live source.** The source counts in the society, atlas, coupled, adaptive and transition receipts climb through 105, 145, 176, 207 and 232. [Transition](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/receipt.py#L14-L27) checks inherited source hashes, including 33 test paths and 28 compatibility modules in its 232 entries. A harmless change to a test can trigger old release failures. [Development](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/publish.py#L194-L234) captures broad source globs. The provision view then verifies the development table. Keep old receipts intact.
- **The repeated folder names overstate actual duplication.** A Python syntax-tree scan for identical named functions of at least ten lines found one repeated group, a report table helper in four briefs. This narrow check cannot catch semantic duplication. An absolute-import scan alone found 96 import statements reaching 21 compatibility paths. Prioritise common interfaces and publication plumbing over merging visibly similar experiments.
- **Narratives and model outputs coexist.** The [growth-impact model](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/docs/iraq-integrated-growth-impact-model.md), [benefits model](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/docs/iraq-comprehensive-benefits-model.md), [affordability model](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/docs/iraq-quantified-affordability-model.md) and Rust screens need an explicit relationship to national results. Attach scope, currency, price year, denominator, assumptions and a reproducible source to every quantitative claim. Never add their headline totals together.
- **Optional evidence influences general readiness.** The [Rust pilot](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/crates/cs-analytics/src/minimum_viable_pilot.rs#L251-L265) includes a named railway reference in readiness and remediation. Apply it only to relevant work. Keep historical assessments and add a forward migration if persisted fields change.

## 5. Ordered cleanup plan

The phase numbers correspond to the inventory. Keep structural work separate from changes to economic behaviour. Use small pull requests with an explicit before-and-after check. Each phase has its own checks before anything can be retired.

### Phase 1 · Preserve the evidence and make failures intelligible

Record a reproducible snapshot of this commit, its scenario definitions, receipts, translations, dependencies, licences and exact public paths. Build a dependency map from actual readers, imports, templates, publication commands and CI inputs. Classify observed evidence, estimated data, policy choices, derived controls, report outputs and operational fixtures separately.

Split [CI](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/.github/workflows/ci.yml) into quick national accounting and contract tests, affected-study checks, a full scheduled or release replay, and prototype checks. Run full replay on changes to shared calculation code until dependency selection proves reliable. Maintain the [payment scenario fixture](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/docs/data/payment-scenarios.csv) used by the Rust diff. Keep pinned sources and attribution intact.

**Exit test.** A clean checkout can reproduce the current development and provision comparisons. Historical outputs have a named revision and verified restoration path. A pure documentation change can be distinguished from a changed economic result.

### Phase 2 · Move generated products out of maintained source

Start with one complete study with a known consumer. Build its immutable release bundle, containing source revision, relative paths, file sizes, checksums, scenarios, data licences, templates or template references, and instructions for offline replay. Add an explicit restore command and a local output directory. Verify retrieval on a clean checkout with the network disabled after restoration.

The [provision reader](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/__init__.py#L13-L24) checks the development receipt, table and configuration. Change this dependency to accept an in-memory national result or a checked release file. Provide a fallback download or static landing page at existing public URLs before withdrawing tracked HTML. Document any unavoidable raw URL change. Expand to all 44 files only after the first migration succeeds. Store small deterministic fixtures for routine CI. Continue testing full published runs on the appropriate revision.

**Exit test.** Every moved artifact restores byte-for-byte or passes its documented semantic comparison. Readers work offline, links resolve, language resources load and a normal run leaves the checkout clean. Retain the old bundle for rollback. Do not rewrite Git history.

### Phase 3 · Establish an independent opening state

Separate observed national stocks and flows, documented commitments, reconciliation adjustments and optional proposals. Give every source a date, confidence, units and coverage. Move acquisition of outside materials to explicit import commands. Preserve any shared physical algorithms and their licences where they are genuinely useful. The national package should run without neighbouring checkouts or a mandatory proposal.

Preserve the old railway identity, timing and tail checks as scenario-specific tests. Add cases with zero proposals, an alternative supplier, a cancellation and a delayed start. Trace public cash, reserves, imports, maintenance, asset life and capacity claims independently.

**Exit test.** Switching every candidate off preserves existing provision and documented commitments. Swapping an unselected supplier changes no opening balance or outcome. Adding an asset changes exactly the accounts it consumes or supplies. The previous conditional comparison remains replayable.

### Phase 4 · Make the national economy the source of every primary result

Keep [model.py](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/model.py) as coordinator initially. Extract input validation, opening balances, geographic roll-up and result construction behind tested interfaces. Separate investment selection from production and renewal in [industry.py](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/industry.py). Preserve [finance.py](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/finance.py) as the sole monthly settlement authority. Couple the funding decision to [physical delivery](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/national/delivery.py). Define one product record, one asset lifecycle, one counterparty posting and one set of household and place identifiers.

Turn the provision calculation into a national reporting and policy layer. Put fiscal and desalination decisions into the relevant national mechanisms. Move the fixed-output firm and local workshop to bounded examples. Convert the seven business proposals into a small named comparison set. Keep them available for tests. Develop national alternatives from unmet requirements, import categories and usable assets across sectors.

**Exit test.** Demonstrate national import rationing, an expired export contract, independent oil price and volume changes, drought with coincident peak electricity demand, a fully automated service with zero distributable profit, and failed renewal of an imported component. Physical stocks balance. An internal transfer cancels nationally. Unfunded services remain visibly unmet. A promise to a resident changes delivery only through a financed allocation.

### Phase 5 · Give users one route through the work

Put the national question, the current limits, a single comparison and one documented run command at the top of the README. Use one canonical economic principles document and one methods map. Keep an archive catalogue with stable study identifiers, previous comparisons and replay commands. Link technical proposals from the appropriate mechanism. Move reference tables for external projects to the source register.

Merge `COMPLETION_CHECKLIST.md`, `IMPLEMENTATION_STATUS.md`, `FINAL_SUMMARY.md` and `SPECIFICATION_AND_FIXTURE_RESULTS.md` into a concise, scoped status and test-evidence index. Preserve unique limits, commands and institutional caveats. Update [the book builder](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/scripts/build_ebook.py#L40-L75), documentation index, API reference and bilingual briefs before retiring their previous paths. Keep disclosure guidance visible.

**Exit test.** The README, CLI help, national landing page, book and archive agree on the current model. Users can run the national comparison without a payment-system setup. Local links, published downloads, commands and translations are checked.

### Phase 6 · Consolidate studies by question and contract

| Existing families | Retain in the active model | Preserve as historical comparisons |
| --- | --- | --- |
| Original workbench, sweep, renewal, upkeep and synergy | Investment constraints, asset vintages, maintenance, joint resource limits | Original experiment designs, matched controls, large result grids and reports |
| Household, services, choices and society | Household incidence, service rules, procurement, supply and distribution | Earlier population denominators, policy experiments and publication formats |
| Atlas, coupled, adaptive and transition | Regional evidence, supplier contracts, innovations and technology access | Previously published pathways, sampling rules, locations and ownership comparisons |
| Development and provision | National scenario assembly, annual and monthly outputs, coverage and rights | Earlier three-business and seven-business runs, isolated demonstrations and assumptions |

Introduce common scenario validation, result serialization, localisation and report rendering where contracts agree. Migrate imports to authoritative engine modules before removing forwarding paths. Keep an old-command compatibility window. Avoid unifying different definitions of a resident, adult, firm, location or annual price just because the column names resemble each other.

**Exit test.** Each mechanism has one current owner. Every historical study is either reproducible from its recorded version or explicitly marked incomplete with the missing evidence. The active path has no dependency on an archived implementation.

### Phase 7 · Separate operational software without breaking it

Keep the Cargo workspace intact initially. Distinguish national research, Rust analytical and civic experiments, and the payments stack in navigation and CI. Any later move must account for the lockfile, relative crate dependencies, embedded templates, PostgreSQL migrations, protocol generation, mobile bindings and native build scripts. A repository split is optional after these boundaries hold.

The Android protocol entry is a symlink to the common schema. The Kotlin mobile core includes a generated binding. Preserve the [Rust interface](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/crates/cs-mobile-core/src/cs_mobile_core.udl), verify generation before replacing checked-in output and keep iOS and Android compatible. Retain the migration chain. Apply schema changes forward. Run a fresh database install and an upgrade from retained fixtures.

**Exit test.** National runs need no Cargo, wallet or database. Rust workspace checks, API and protocol fixtures, migration tests, mobile builds and dashboard checks are scoped to their respective products. No prototype can make an unverified policy claim appear as a national result.

## 6. First release after cleanup

Publish one Iraq comparison with an independent continuation, repair-first strategy, domestic capability expansion, export strategy and integrated alternative. Apply identical national stresses to each. Vary service rights and ownership independently. Publish what binds, when, where, who bears it, which alternatives were rejected and what additional capability would close the gap. Keep infeasible runs visible.

The first release succeeds when it can answer **which investments let Iraq deliver more of the agreed living standard with fewer recurring foreign dependencies, while retaining the ability to trade, maintain assets and improve again**. A smaller repository is a useful consequence.

### Verification and limitations

I enumerated the complete Git tree, verified 821 blobs against their Git identities, including every Python, Rust, Kotlin, Swift and SQL source file and all Markdown documents, and checked the source entries in six study receipts. The inventory marks the remaining 171 files as metadata only. Source matching verifies identity. It does not validate every implementation.

The national reproduction checks passed using Python 3.13. The focused tests comprised 35 national, fiscal, delivery and experiment tests, 29 development tests and 9 provision tests. I also compared ten annual fields for all 975 published linked observations, checked the common rail schedule and reconciled served plus unmet electricity with load in all 1,950 annual rows. I tested the offline report’s selection and CSV logic using Node. Browser appearance, the entire historical CI suite, Rust execution, databases and native mobile builds were outside these verification results.

This review proposes a migration. No files were removed, no history was rewritten and no change was submitted to GitHub.
