# What changes when two programmes share a budget?

> **Earlier study · 2027–2051.** Examine what happens when two programmes compete for one budget and workforce. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

[National study guide](../README.md) · [Previous maintenance comparison](../upkeep/) · [Model assumptions](../METHODS.md)

[Four-page brief](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/synergy/output/pdf/iraq-synergy.pdf) · [Download the offline comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/synergy/index.html) · [Programme results](data/summary.csv) · [All 12,900 runs](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/synergy/data/runs.csv) · [Reproduce the study](#reproduce-the-study)

**Combining programmes sometimes kept services running. No pair beat both standalone programmes on job-years and household bill relief together.** The strongest reason to test smaller projects is that the larger versions can promise more equipment than operators can maintain and replace.

Save [index.html](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/synergy/index.html) and open it in a browser. The three examples separate the effects of smaller investments, competition for shared resources and the assumed contribution of freight hubs. The page works offline. Choose English, العربية or کوردیی سۆرانی to compare the same figures, funding conditions and protection tests. Changing language preserves your selections. Arabic and Sorani Kurdish text needs local review. The [original national workbench](../STUDIES.md#open-the-original-workbench) uses a separate set of scenarios.

The [household study](../household/) reuses 645 cases here to test who can pay when each area and income group retains its own savings.

## What the budget could sustain

Every case covers 2027–2051 with the same **$1bn annual reallocation** within existing public investment. The programme cap covers asset orders, training, overlap and income protection. Public buyers can spend up to $480m per year on service contracts within that same $1bn. Operators can also draw on previously accumulated funds for replacement. The unused allocation stays with existing work. Dollar figures are undiscounted constant model USD.

| Annual cap | Joint stress cases | Protected services | Also shared gains | Beat the standalone average on both measures | Shared gains and beat the average | Beat both standalones |
|---|---:|---:|---:|---:|---:|---:|
| $65m | 4,608 | 296 | 112 | 492 | 24 | 0 |
| $130m | 4,608 | 225 | 80 | 1,348 | 55 | 0 |

[Stress cases by pair](data/pairs.csv) · [Reference cases](data/reference.csv) · [Exact tests](analyse.py)

- **Protected services** require an actual replacement cycle with no unreplaced assets, missing deposits, outstanding operator or service payments, year-end arrears, external financing shortfalls or deferred upkeep. Every component must deliver in all 25 years, with operating activity at least 50%. Minimum service access is 0.50, wage coverage 75% and essential electricity coverage 99%.
- **Shared gains** also require more job-years, lower household bills after fees and less cumulative unfunded household spending than Continuation under identical conditions. One job lasting ten years counts as ten job-years. This national test can mask losses to individual households. All runs leave household expenditure unfunded.
- **Better on both measures** means exceeding the benchmark by more than one job-year and $1,000 of bill relief. We compare the joint allocation with the average outcome of choosing either full-cap programme, then with each individually. A pair can beat the average while sacrificing one objective relative to a standalone option.

Only 16 of 128 stress settings allowed any pair to protect services. Shared gains occurred in eight, all with reference oil and water inflows, bank funding of $1.8bn per month and 18% grid losses. No pair protected services across all stresses. In the separate reference setting, 36 of 36 pairs protected services at $65m and 26 at $130m. Respectively 14 and nine also delivered shared gains. These counts describe the experiment and carry no probability.

## Three decisions to inspect

### Can the same money cover two obligations?

In **setting 826**, Cooling alone missed $15.15m in renewal deposits and People & culture alone deferred $31.49m of upkeep. At a combined $130m cap the equal split covered both. Public contracts cost $6.16bn over 25 years. Relative to Continuation the joint case added 219,935 job-years, relieved bills by $48.88m and reduced cumulative unfunded household spending by $2.03bn. Peak annual unfunded household spending still reached $29.96bn.

This was one of five $130m stress cases where the joint programme protected services and neither standalone did. Only this case also passed the shared gains test. Smaller standalone programmes at $65m each covered upkeep and deposits too. Before assuming a benefit from integration, check the scale each operator can sustain.

### Does the combination add anything beyond smaller orders?

In the **reference setting**, Maintenance plus Trade and reuse generated 242,401 additional job-years and $390.24m in bill relief. At a $130m cap the comparison depends on what the alternative is.

| Joint result less benchmark | Extra job-years | Bill relief | Public contracts |
|---|---:|---:|---:|
| Average of the two full-cap results | +8,263 | +$16.477m | +$175.259m |
| Sum of the two independent $65m changes | −65 | −$0.192m | +$1.153m |

The second test sums incremental effects against the same Continuation and programme payments that are zero in Continuation. Adding two entire economies would double-count the baseline. Separate runs also avoid competing for electricity, crews and imports. The joint run shares those constraints. Of 4,608 stressed pairs at $130m, 150 beat the sum of the half-size gains on jobs and bills. None of those 150 met the shared gains test.

### Can better freight handling support storage?

The [freight comparison](data/freight.csv) switches off just one assumed effect. In the linked case 1.2% of freight tonnage handled expands the following year's import allowance. Both versions keep the freight service and the separate contribution of customs processing. The first year is identical.

With port space limited to 4,500 tonnes per year through 2035, **96 of 576** comparisons used more port space and added job-years. Of these, 88 increased bill relief, eight reduced it and 90 left more equipment unreplaced. At the higher 85,000-tonne allowance, all 576 comparisons left actual use and employment unchanged.

In **setting 530**, Storage plus Trade and reuse used an extra 2,256 tonnes of the 227,460 tonnes of additional room over 25 years. The link added 3,199 job-years and $1.574m in bill relief, with $99.941m more public contracts. Deferred upkeep fell $62.648m while unreplaced equipment increased $1.303m. Both versions failed protection. Verify the assumed link against freight records and clearance delays before treating it as a policy lever.

## How the five projects fit together

| Question | Evidence and boundary |
|---|---|
| Who pays and who competes? | [Cylinder Seal](../README.md) combines weights before placing orders. Maintenance allocates 100% to repair and Trade and reuse allocates 16%. An equal split gives one repair operator 58% of proposed orders, with one stock and one renewal account. Realised spending depends on constraints. |
| What happens when power or water runs short? | [EcoCollect](https://github.com/modernecotech/EcoCollect/tree/main/national) supplies resource allocation, storage, recovered materials and the integrated Baghdad cash schedule. |
| How does a shortage affect later AI service? | [OpenSourceDataCentre](https://github.com/modernecotech/OpenSourceDataCentre/tree/main/data/ai-ready#what-happens-after-power-returns) traces lost service revenue through equipment replacement in a separate power example. City records hosting and incremental national workloads have separate costs. |
| Is rail counted twice? | [OpenSourceRail](https://github.com/modernecotech/OpenSourceRail/tree/main/cities/Baghdad#how-baghdad-enters-the-national-accounts) supplies the full network. Its cost enters once through Baghdad. Its first major renewal in 2053 sits outside this study. |
| How can another team check the exchange? | [platform-automation](https://github.com/modernecotech/platform-automation) verifies the pinned versions, 300 monthly accounts and cross-project payments in setting 530. [Browse all project guides](../PROJECT-GUIDES.md). |

## What varied

The [study design](../sweep/design.json) crosses seven two-level assumptions. Oil sales and receipts are 80% or 100% in 2030–34, renewable water inflow 60% or 100% in 2030–40 and programme port space 4,500 or 85,000 tonnes annually through 2035. Across 2027–51, grid losses are 18% or 32%, monthly bank funding $1.1bn or $1.8bn, technicians 18,000 or 31,500 and capital costs 100% or 128%. The [reference](../renewal/design.json) sets losses to 25%, oil, water and costs to baseline and the other resources to their higher levels. Heat stays at reference and AI eligibility at 32%. The [maintenance rule](../upkeep/design.json) allows a 3,000-person crew, reserves up to 2,500 qualified workers before expansion and makes deposit support conditional on at least 50% activity.

Nine packages form 36 unique pairs. Each receives a 50/50 split of proposed weights. Every one of 129 settings contains one Continuation, 18 standalone cases, 72 joint cases and nine additional $130m freight controls. This gives **12,900 runs, 322,500 simulated years and 3,870,000 monthly accounts**. The 2,451 matching controls also appear in the maintenance comparison. Freight controls include Trade and reuse alone plus all eight pairs containing it.

The [source register](../inputs/sources.json) distinguishes reported values and assumptions. Rules for splitting, funding, protection and freight are assumptions. The [reported outcomes](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/synergy/data/runs.csv) are simulated. Household financing, supplier performance and future capacity remain uncertain. The comparison cannot establish fiscal sustainability or predict real-world gains.

## Reproduce the study

Run from `national/` with Python 3.13. Use fresh output directories. The model, browser page generator and tests use the standard library.

```sh
python3 -B -m unittest -q
python3 -B -m synergy.analyse synergy/data --check
python3 -B -m synergy.explore --check
python3 -B -m synergy.case /tmp/iraq-storage --first Storage --second "Trade and reuse" --cell 530
python3 -B -m synergy.batch /tmp/iraq-pairs-new --workers 8
python3 -B -m synergy.analyse /tmp/iraq-pairs-new
diff synergy/data/receipt.json /tmp/iraq-pairs-new/receipt.json
```

The [case exporter](case.py) accepts `--percent` from 1 to 99 for the first named package and `--limit` above zero up to $520m. Read `case.json` for the recorded order and weights. Compare `annual.csv` with `first_full.csv`, `second_full.csv`, `first_share.csv`, `second_share.csv` and `continuation.csv`. Freight cases also export `without_hub_effect.csv`. Use `applications.csv` for actual import space and `transactions.csv` for payments. Money ending in `_m` denotes millions of USD, `_mm3` million cubic metres and `_pp` percentage points.

Both local runs, with eight and nine workers and different hash seeds, produced byte-identical tables and [receipts](data/receipt.json). The [maximum balance residuals](data/residuals.json) stayed below 0.00001 in model units. CI verifies comparisons from the stored records and reruns selected cases. Independent observations are still needed to test predictive accuracy. To refresh the browser page, run `python3 -B -m synergy.explore`. For this edition's brief use ReportLab 4.5.1 and `python3 -B -m synergy.brief /tmp/iraq-synergy.pdf`. Review the narrative when inputs change.
