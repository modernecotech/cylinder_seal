# Designing a national experiment

For ordinary payments and comparisons of borrowing, ownership and government rules, start with [the policy experiments](choices/). The [paired comparison page](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/choices/index.html) reads computed results offline. To run your own values, see [the policy commands](choices/README.md#start-with-ordinary-payments). Use `opening_reserves_m`, `reserve_floor_m`, `held_fx_m` and `foreign_share` separately. The [controls](choices/design.json) also include public payment exposure, replacement priority, crew reservations, grant and debt funding and supplier quality.

The commands below reproduce the earlier workbench. Both routes accept a reallocation above $5bn. The upper bound for this particular source is the inherited investment budget less the largest annual rail charge, calculated in [the driver validator](drivers.py). The catalogue below reports the resulting maximum for `annual_ceiling_m`. This bound has no bearing on separately financed investment.

Use [the published tables](published/) for the reviewed comparison. To explore the same data offline, open `results/index.html` and choose **Experiment**. Change the five controls independently. The ten rows share the same conditions. Select a package at the top of the page to change the chart. The experiment always covers 2027–51 under **Renewal first**. The main scenario and year selectors control the rest of the page.

## Run your own assumptions

Choose **Download these settings** to get an editable JSON file for one setting. Or start from the [worked example](inputs/example.json). From the national directory run the following with Python 3.11 or later and an empty output directory.

```sh
python3 -B experiments.py inputs/example.json my-experiment
```

This example runs three portfolios under six combinations of childcare uptake and material quality. It also changes the common budget, oil sales, generation, technician availability and network losses over time. It writes 18 summaries to `cells.csv`, 450 annual rows to `annual.csv`, nine contrasts to `effects.csv` and the complete user specification to `experiment.json`. To replay, pass that last file to the same command with a fresh directory and the same study revision. To use your download, replace `inputs/example.json` with its path.

The example below isolates an investment decision. A bid for milk collection competes with solar installation. The oil shock lasts five years. The four combinations of port access and grid losses apply to both packages.

```json
{
  "scenario": "Renewal first",
  "packages": ["Continuation", "Chilled milk"],
  "mixes": {"Chilled milk": {"dairy": 0.6, "solar": 0.4}},
  "paths": {"oil": [[2030, 0.8], [2034, 0.8], [2035, 1]]},
  "axes": {
    "port_capacity_t": {"years": [2027, 2035], "levels": [4500, 85000]},
    "grid_loss": {"years": [2027, 2051], "levels": [0.18, 0.32]}
  }
}
```

- **Scenario** selects the underlying rules in [policy.json](inputs/policy.json). Choose a funded rule to test contract limits. In a commercial case there is no such budget. The same investment authorisation applies to every package in a given year. Continuation retains that money in inherited investment.
- **Packages** start with Continuation. Add an existing package or a distinct mix of positive [industry weights](inputs/industries.csv) summing to one. Each proposal competes for actual cash, skilled workers, testing, foreign currency, credit and freight capacity each year. A weight is a bid share. It does not guarantee spending.
- **Paths** use ordered pairs of year and value. A custom path replaces the named path for that driver. Before its first point the underlying scenario rules apply. Between points the value interpolates linearly. The last value persists through 2051. Use adjacent years for a step change.
- **Axes** set independent constant levels in inclusive year windows. Outside the window the underlying scenario resumes, including any named paths. Outstanding debt, prior damage, installed assets and other stocks carry forward. Use one level to fix a condition or multiple increasing levels to compare it. Omit axes to run just the paths. The same variable cannot appear in both sections of a custom specification.
- [Drivers](inputs/drivers.json) give the model section, suggested low and high levels and unit for each of 40 controls. For example, `oil` changes both crude sales and government oil revenue. The separate receipt shock affects the treasury share. `grid_loss` replaces any named loss shock. `generation` scales available domestic output. `grid_growth` compounds annually after 2027. `heat` scales the cooling component of demand and avoided cooling energy, leaving irrigation seasonality and savings per pump unchanged. Freight prices change delivered capital costs while the original regional location weights stay fixed.
- Each additional axis multiplies the number of simulations by its number of levels. The runner evaluates every combination in input order. It uses no sampling, network calls or automatic selection of a winner. Very large designs take time and memory proportional to the run count. Use separate small designs for distinct decisions.

## Input domains and worker payments

Run `python3 -B -m choices --drivers` to see both the suggested ranges and the accepted values. A null endpoint means that side of the interval is open. Both command-line runners use the same [validation](drivers.py). They preserve values beyond the suggested intervals. The policy runner reports those settings under `outside_guidance` in its summary and saved `case.json`. The experiment runner writes `outside-guidance.json` when a path or an axis goes beyond the suggestions.

| Input | What still limits it |
|---|---|
| Shares, fractions and yields | Between zero and one inclusive. First-year commissioning can be zero. |
| Output, capacity, prices and resource quantities | Nonnegative. Capital cost and the heat multiplier must be positive because the model divides by them. |
| Grid growth | At least −1 so that capacity stays nonnegative. |
| Migration | Signed. All resulting population cohorts must remain positive. |
| Public reallocation | Zero through the unprotected investment budget. Separate external facilities have their own commitments and repayment schedules. |

For example, `visitors` above one raises potential demand. Overnight stays remain constrained by available capacity and the resident reservation at peak times. If higher oil receipts create a treasury surplus, that cash clears arrears and retires debt, with any remainder going to the contingency account. The order of those uses is an assumption. Check `principal` and `contingency deposit` in the monthly transactions.

The following illustration combines a changing worker share with annual deflation of 1% and currency appreciation of 3%. Use a new output directory.

```sh
python3 -B -m choices --profile development \
  --changes '{"inflation":-0.01,"depreciation":-0.03}' \
  --paths '{"worker_share":[[2027,0.25],[2032,0.40]]}' --out worker-test
```

Both rates are constant financing assumptions and must exceed −1. Existing workshop bank principal scales by `1 / (1 + inflation)`. External workshop and public grid principal scale by `(1 + depreciation) / (1 + inflation)`. In this example domestic debt rises in real terms while foreign principal falls before payments.

In `funding.csv`, workshop `profit_m` is operating cash after costs, tax and deposits. Deduct loan interest, principal payments and reinvestment to obtain current cash eligible for sharing. Earlier savings, new loans and owner contributions cannot generate payouts. Public support, operating reserve draws, owner debt support, uncovered renewal provisions or overdue debt exclude a payout for that year. The workshop records `distributable_m` and `worker_distribution_m` when a share path is supplied. Each payment reaches households once and reduces cash available to the owners. Other programme operators use their existing operating rules. The separate PET supplier chain has no employee share mechanism.

This run pays workshop employees about $452,000 in 2027. From 2028 onward their share rises or holds while actual distributions stay at zero. Compare `distributable_m` with the debt payments and the reinvestment line in `firms.csv`. These are simulated cash flows under the stated assumptions.

A mathematically valid combination can still be infeasible. For example, holding oil sales at 55% from 2027 can exhaust all deferrable payments. The runner reports the offending portfolio, setting, month and shortfall. It stops before writing a partial comparison. Testing deeper stresses requires an explicit priority rule for missed protected payments. Other shortages within the model remain in the results, including arrears, reduced consumption, deferred maintenance and stopped operations.

## Reading the results

The [published design](inputs/design.json) uses two levels for each of five variables. The 32 combinations give 320 national runs including 32 matching Continuation runs. Compare rows by the setting values and package. Cell numbers are local to each design. A downloaded single setting becomes cell 1.

| Measure | Interpretation |
|---|---|
| `extra_job_years` | Sum of annual changes in positions versus the same setting's Continuation. A lasting job can contribute in multiple years. |
| `extra_bill_relief_m` | Total household savings less fees relative to Continuation. Negative means higher bills. |
| `extra_imports_m`, `extra_water_mm3` | Change in cumulative imports in USD millions and water demand in million cubic metres. |
| `mean_reliability_pct` | Mean annual percentage of electricity demand served. A change in this measure is in percentage points. |
| `peak_*`, `closing_*` | Largest annual observation or final stock. These are levels. |
| `unreplaced_m`, `unfunded_renewal_provision_m` | Value retiring without replacement and annual shortfalls in deposits for future replacement. They answer different questions and should not be added. |
| `outcome` | First applicable warning in [screen order](comparison.py). Inspect all gap columns. A lower renewal bill can simply reflect fewer assets built. |

For each varying driver, subtract the result at its lowest level from the highest at each matched setting of all other factors, then average those differences. For each pair, subtract the first driver's effect at the second driver's lowest level from its effect at the highest. A positive interaction means the first change has a larger numerical effect when the second is high. For costs this can be adverse. Intermediate levels remain visible in the cells and enter the averages for other drivers. Fixed inputs have no contrast. With only fixed inputs there is no effects file.

These comparisons depend on the selected ranges, years, policy and starting accounts. Equal weighting helps compare model responses across a designed grid. It says nothing about the likelihood of any path. A small average may hide large opposing effects. Use the cell rows to inspect them. The technical details and local evidence gaps are in [methods](METHODS.md#additional-industries-and-evidence).

## Reproduction and review

The national CI rebuilds the standard edition, verifies the complete receipt and compares [the tracked tables](published/) with the rebuild. The publication check independently recomputes 2,250 numerical effects from signed sums over the grid and reconciles capital, retired asset values and aggregate mass. The workbench also provides the detailed monthly and regional accounts for the 210 named runs. The additional 320 cases use the same monthly engine with the same checks and retain summaries in the edition. Run `python3 -B experiments.py inputs/design.json grid` to retain their annual series as well.

For an intentional change to the reference edition, rebuild into a new directory, review the differences, then run `python3 -B publish.py DIRECTORY` to regenerate the compact tables and hashes. Use `--check` for read-only verification. Keep a custom study separate from the reviewed edition.
