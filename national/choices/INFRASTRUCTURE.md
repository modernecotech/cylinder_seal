# Who pays for additional grid equipment?

A public distributor orders equipment to reduce network losses. The [national comparison](README.md) asks how much it can install when an external grant or an external public loan funds the capital. Buyers and suppliers still need workers, working capital, testing, transport and electricity. A funding offer alone produces no electricity.

## Compare the same purchase with two payers

Run these cases from the repository root using new output directories.

```sh
python3 -B national --profile infra_grant --out grant
python3 -B national --profile infra_grant --changes '{"infra_grant_share":0}' --out loan
python3 -B national --profile infra_grant --changes '{"infra_grant_share":0.5,"infra_grant_line_m":250,"infra_loan_line_m":250}' --out shared
```

The assumed annual bid is $100m. The two lines are separate lifetime commitments in [design.json](design.json). The grant case can use only the grant commitment and the loan case only the loan commitment. Splitting a purchase equally across two $250m lines keeps the same $500m total opportunity. Setting both lines to $500m while allowing both to pay half would double that opportunity.

The [facility](../engine/infrastructure.py) quotes the smallest of the bid and the capital each participating source can support at its selected share. A bid with no committed source receives zero. If physical constraints allow only $40m of a $100m order under a 25% grant choice, the grant pays $10m and the lender advances $30m. Unused commitments carry forward. Repaid principal does not replenish a loan line. Neither source finances operating deficits.

Read the annual funding records alongside the procurement decisions and monthly accounts. The separate grid source adds capital outside the inherited investment allocation. Both sources supply foreign currency against actual purchases. The project can use the proceeds for imported components and convert the rest for local costs. A selected gross import allowance can still limit the order. Existing grid operating receipts, upkeep, electricity availability and replacement funding determine sustained service. Do not count the capital transfer, supplier turnover or loan receipt again as national income.

## What remains due?

The grant has no repayment in this experiment. The public loan creates a treasury obligation that competes with other uses of cash. Principal and interest start in the year after each draw. Each year, multiply the opening balance of each loan by one plus assumed depreciation divided by one plus assumed inflation. Charge interest on that revalued balance, then repay the balance divided by the remaining number of instalments. A stronger depreciation assumption raises the real cost of an otherwise identical foreign obligation.

In the [financing test](test_infrastructure.py), five full $100m purchases are funded at 3% interest over eight years with equal inflation and depreciation. The lender receives $500m of principal and $67.50m of interest. The first payment falls in 2028 and the last in 2039. These are undiscounted amounts in constant model dollars for that schedule. Actual national delivery and payments can differ.

For each year, `infra_opening_m` plus `infra_revaluation_m` plus `infra_new_m` less `infra_paid_m` equals `infra_closing_m`. Interest is a separate cash charge. The facility's `runoff()` gives remaining contractual payments beyond the final simulated year with no new purchases. Those amounts remain liabilities. No post-horizon revenues or fiscal capacity are inferred.

The financing terms are illustrative. Appraisal still requires evidence of lender commitments, actual disbursement and exchange terms, local delivery costs, metered loss reductions, operating revenue and the incidence of debt service. A grant also has a cost to its funder. The comparison does not price the donor's alternatives.
