# Choosing a project test and a response to price pressure

The [Rust library](src/lib.rs) exposes two independent policy screens. The [national simulation](../../national/README.md) runs in Python. It calls neither screen. Changing a Rust threshold alone leaves those national results unchanged.

## Who must repay the investment?

Pass a `ProjectAppraisalInput` to [`EconomicOperatingKernel::appraise_project`](src/economic_operating.rs). Choose the funding case first.

| Funding case | What the screen tests |
| --- | --- |
| `ProjectFunding::PublicGrant` | An approved grant covers the stated capital cost in USD. A separate annual appropriation covers operating costs. The public value assessment supports the project and has a nonempty evidence reference. |
| `ProjectFunding::Borrowing` | The oil equity draw stays within the specified fiscal cap, both in billions of USD. A cash flow source is identified. The base debt service coverage ratio (DSCR) meets the selected minimum. A weak stress ratio triggers a warning. Use this case when any project debt remains, including mixed financing. |

A school in the tests has a USD 100,000 grant and a USD 15,000 annual operating budget. Removing one dollar from either appropriation fails the corresponding check. The grant case omits debt and sales tests entirely. The caller supplies the public value judgement. The screen cannot authenticate evidence, guarantee payment or establish funding for future years.

Both cases retain checks on authority, maintenance reserves, local capability, procurement, privacy and citizen appeals. Estimated public benefits remain separate from distributable cash. Inspect the returned reasons before using `can_allocate_capital`. Passing a screen issues no payment or dividend.

The original `evaluate_hard_gates(&HardGateInput)` entry point retains the borrowing scenario with a base minimum of 1.30 and a stress warning below 1.10. New borrowing cases can set both thresholds explicitly. These project ratios are distinct from the holding company's dividend test.

## What if food prices rise?

Call [`MacroStabilityEngine::review`](src/macro_stability.rs) with the same input under each policy. Read the returned `assessment`, `gates` and `can_scale()` together.

| Choice | Response to 21% food inflation with other indicators held at the test values |
| --- | --- |
| `MacroPolicy::Advisory` | Keep the measured pressure and flag the price rise for review. Compare storage and distribution investment with targeted food support. The numerical signal alone leaves expansion open. |
| `MacroPolicy::LegacyStops` | Apply the original numerical thresholds. This example fails the food inflation check and recommends stopping expansion. The original `assess` and `evaluate_gates` methods retain this behaviour. |

Advisory treatment covers all numerical indicators, including credit, liquidity and foreign exchange. Both policies still check distribution phasing, policy coordination, central bank independence review and foreign exchange transparency. The screen does not estimate how a new cold store would change prices. That requires a separate supply, cost and demand comparison.

Run `cargo test --locked -p cs-analytics` from the repository root to reproduce these examples.
