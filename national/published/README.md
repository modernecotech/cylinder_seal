# Iraq · simulated national comparisons

These are the original ten-package experiments. The [national study guide](../README.md) connects them to the later [stress](../sweep/), [renewal](../renewal/), [maintenance](../upkeep/) and [combined portfolio](../synergy/) studies. Each study defines its own comparisons and reuses some controls.

All ten packages use the same $1bn annual ceiling within existing capital spending for 2027–51. Amounts are undiscounted constant model USD. These are conditional simulations. No probability, financing commitment or forecast is implied.

- [Named scenarios](comparison.csv) cover ten packages under each of 21 sets of conditions.
- [Crossed conditions](cells.csv) use Renewal first and vary oil revenue and sales, water supply, network losses, cooling demand and programme port access independently. Every cell has its own Continuation run.
- [Effects](effects.csv) give endpoint differences for every factor and pair. See the [design](../inputs/design.json), [units and interpretation](../EXPERIMENTS.md), [sources](../inputs/sources.json) and [methods](../METHODS.md).

## How far can results move?

Each range is the minimum to maximum across 32 settings. Job-years and household bill relief are changes from the matching Continuation run. Negative relief means households pay more. The endpoints in different columns may occur under different conditions. Unreplaced capital excludes missing provisions on assets still in use.

| Programme | Extra job-years | Bill relief $m | Unreplaced $m | Mean demand served | Cases passing all screens |
|---|---:|---:|---:|---:|---:|
| Continuation | 0 to 0 | 0.0 to 0.0 | 0.0 to 0.0 | 59.0% to 76.0% | 0 |
| Maintenance | 189,733 to 706,352 | 252.2 to 1,261.9 | 0.6 to 2,310.1 | 59.0% to 76.4% | 0 |
| Cooling | 75,250 to 414,182 | 28.1 to 703.0 | 0.0 to 1,832.5 | 59.0% to 76.4% | 0 |
| Food & water | 150,087 to 639,378 | -1,516.8 to -396.7 | 162.9 to 1,872.0 | 59.0% to 76.0% | 0 |
| Enabling systems | 46,690 to 496,620 | -0.5 to 0.0 | 7.5 to 1,038.0 | 59.0% to 76.6% | 0 |
| Storage | 11,671 to 371,471 | -20.9 to 531.7 | 0.0 to 688.0 | 59.1% to 77.4% | 0 |
| People & culture | 112,633 to 507,741 | -1.0 to -0.2 | 140.7 to 1,722.2 | 58.9% to 76.0% | 0 |
| Local livelihoods | 114,175 to 518,895 | -1,727.6 to -309.9 | 345.8 to 1,669.7 | 59.0% to 76.1% | 0 |
| Trade and reuse | 82,398 to 510,941 | 74.2 to 553.1 | 8.9 to 999.9 | 59.0% to 76.3% | 0 |
| Mixed | 81,374 to 517,490 | -533.5 to -91.6 | 34.9 to 1,371.2 | 59.0% to 76.5% | 0 |

The screen reports one issue per run in severity order. Check the other funding columns even when a higher priority issue is reported.

- Financing breach in 160 runs
- Household funding unresolved in 16 runs
- Renewal gap in 144 runs

## What matters for Mixed?

Rows with a single driver measure the average change from its lower to higher level. Rows with two measure how much the first effect changes when the second driver rises. Each comparison holds the other conditions fixed before averaging. Electricity is the annual share served averaged over 25 years, expressed here as a change in percentage points.

| Driver | Second driver | Matched sets | Extra job-years | Bill relief $m | Electricity pp | Unreplaced $m |
|---|---|---:|---:|---:|---:|---:|
| oil | — | 16 | +194,783.35 | -155.58 | +0.14 | -308.85 |
| inflow | — | 16 | +52,901.79 | -69.75 | +0.02 | -322.27 |
| grid_loss | — | 16 | -56,200.72 | +32.65 | -12.53 | -7.13 |
| heat | — | 16 | -17,566.88 | +55.04 | -4.68 | -0.40 |
| port_capacity_t | — | 16 | +104,731.41 | -107.77 | +0.11 | +696.97 |
| oil | inflow | 8 | +498.23 | +4.70 | -0.02 | -117.57 |
| oil | grid_loss | 8 | -44,398.67 | +9.81 | -0.07 | -22.12 |
| oil | heat | 8 | -14,939.80 | +36.27 | -0.03 | -3.76 |
| oil | port_capacity_t | 8 | +94,948.57 | -56.61 | +0.06 | -383.71 |
| inflow | grid_loss | 8 | -9,475.67 | +10.83 | -0.02 | -12.74 |
| inflow | heat | 8 | -3,779.30 | +11.73 | -0.00 | +1.11 |
| inflow | port_capacity_t | 8 | +11,678.22 | -20.40 | -0.01 | -411.54 |
| grid_loss | heat | 8 | +15,387.66 | -68.66 | +0.77 | +1.07 |
| grid_loss | port_capacity_t | 8 | -27,890.24 | +7.02 | -0.06 | +26.91 |
| heat | port_capacity_t | 8 | -5,797.99 | +16.59 | -0.02 | +5.30 |

Run `python3 -B publish.py results --check` from the national directory after rebuilding with Python 3.13. CI compares these tables byte for byte. [Hashes](hashes.json) cover the numerical outputs and their versioned inputs.
