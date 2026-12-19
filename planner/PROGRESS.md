# Who benefits from national growth?

[National progress](https://modernecotech.github.io/cylinder_seal/#national-growth) · [Resident income](https://modernecotech.github.io/cylinder_seal/#resident-gains) · [International relations](https://modernecotech.github.io/cylinder_seal/#international)

A country can produce much more while a family’s basic order barely changes. In the opening national simulation, annual output per person grows about 26-fold between 2027 and 2050. The real monthly value of the basic order **falls 3.4%**. The cash dividend from net operating surplus accounts for the increase in the equal resident share. Without that surplus the cash component can disappear.

These are conditional results from the Rust planner’s ambitious plan 991487. No part of the assessment presumes that all projected customers, qualified workers or installations exist.

## How much reaches a resident without a wage?

Each figure below is a monthly average per resident in IQD at the model’s opening retail prices. The age and work status of a resident have no bearing on the common entitlement. Totals use unrounded amounts.

| Year | Basic order | Variable cash dividend | Basic plus dividend | Additional family orders | Direct services |
|---|---:|---:|---:|---:|---:|
| 2027 | 207,159 | 275 | 207,434 | 0 | 27,971 |
| 2030 | 202,370 | 5,811 | 208,182 | 0 | 27,971 |
| 2035 | 198,656 | 137,038 | 335,694 | 0 | 32,344 |
| 2040 | 198,842 | 186,425 | 385,267 | 226,715 | 32,344 |
| 2045 | 199,167 | 722,655 | 921,822 | 997,906 | 32,344 |
| 2050 | 200,022 | 1,899,972 | 2,099,994 | 2,857,565 | 32,344 |

- **The basic domestic order** covers a basket. Direct public provision offsets part of that basket. A fixed nominal choice allowance loses buying power if prices rise. Physical minima protect specified products. Imported fallback, targeted supplements and back payments have separate accounts.
- **The cash dividend** distributes a fraction of eligible surplus equally. The model sets aside funds after existing claims, including renewal needs, worker insurance and training. A reservation in December pays in January. Unpaid senior obligations can prevent a distribution. Each payment transfers existing value.
- **Additional family orders** receive production-backed digital IQD upon eligible domestic delivery. Availability depends on orders, unclaimed supply and the inputs Iraq can finance. They appear separately because their size is uncertain.
- **Direct services** are in-kind provision valued at modelled cost. A payment cannot establish local service quality or access. Household spending can draw on the same receipts, wages, insurance or savings. Adding spending to income double-counts value.

The resident view averages the 12 monthly payments after dividing each by its own retail price index. The existing December account shows nominal amounts for one month. The two displays answer different questions.

### What if Iraq shared surplus earlier?

In the original study 14% goes to residents until a completed year supplies at least half the machinery orders locally, with no new draws and no missed basic orders. The following year uses 50% under the ambitious policy or 30% under the reference policy. This test repeats annually. The opening run first uses 50% in 2033.

The **Apply from first surplus** option replaces this test with any selected fraction of eligible surplus across the economy. It affects the next month’s receipts, wallets, demand and the cash available to producers. The basic entitlement continues under its original supply rules. Select **Use study rule** to restore the earlier policy. The [sharing experiment](experiments/sharing.json) holds the rest of the inputs fixed.

| Resident allocation | 2050 real shared IQD per month | 2050 purchases per person, 2024 USD | Months with wider gaps, 2027–50 | Basic and FX test |
|---|---:|---:|---:|---|
| Original study | 2,099,994 | 75,968 | 131 | Pass |
| 0% | 202,413 | 62,923 | 125 | Pass |
| 14% | 617,381 | 65,666 | 132 | Pass |
| 30% | 1,200,495 | 70,381 | 132 | Pass |
| 50% | 2,046,479 | 73,639 | 132 | Pass |
| 75% | 2,354,034 | 57,630 | 100 | Pass |
| 100% | 155,135 | 1,927 | 273 | Shortfall |

The 75% run raises the real amount shared per resident and reduces months with wider gaps, while overall purchases fall. The 100% run fails the combined test and has no cash dividend in 2050. The solver retains failing cases so readers can investigate. These comparisons establish neither an optimal share nor a funding commitment.

## What does national progress measure?

The question is how widely progress is shared across different parts of daily life. The [Rust calculation](src/progress.rs) compares each observation to the opening year of **the same scenario**, at the displayed precision. Each year has separate counts of improved, unchanged and declining indicators. There are no GDP or HDI weights. Inspect the change in units alongside the count. A small movement and a large one each change the count once. The original million-case policy search retains its historical objectives for reproducibility.

| Area | Measure and interpretation |
|---|---|
| Economic security | Real monthly value of the basic domestic order per resident |
| Collective returns | Real monthly cash dividend per resident |
| Wider provision | Months in the year meeting the broader supply and staffing tests |
| Housing | Missing adequate homes per 1,000 residents. Fewer is better. |
| Health | Funded health service years as a percentage of resident years |
| Learning | Funded adult course completions per 1,000 residents |
| Mobility | Shared minibus bookings per 1,000 residents |
| Culture | Music attendances per 1,000 residents |
| Restoration | Square metres of marsh restored and inspected per 1,000 residents |
| Water | Ecological water deficit in million cubic metres. Less is better. |
| Reliability | Months with essential power and required water supplied |
| International trade | Commercial programmes with a positive simulated repeat collection that year |
| Reciprocal work, if specified | Distinct partners with a matched joint service in the year |

The opening run improves **9 of 12** indicators by 2050. The basic order declines. Two utility indicators hold steady at their best possible level. Across the full 288 months there are still **131 months with wider gaps**. Compare the common measures individually if the optional thirteenth measure is active in only one plan.

These are national supply or activity indicators. Bookings and attendance can include repeated use. A new delivery method could make some activities unnecessary. Fewer trips could mean easier access or a lost service. Check resident experience before treating any movement as a welfare gain. The planner leaves individual access, time people control, happiness and diplomatic trust unverified. The [everyday-life assessment](../national/EVERYDAY.md) describes the evidence needed.

## International relations and mutual benefit

Choose **International relations**. The country list includes the six neighbouring states and partners further afield. The 11 existing commercial programmes use their own work budgets, collection histories and producer margins. The Syria and Iran entries start as proposals for environmental cooperation. Users can enter another partner name.

In the opening scenario, the 11 programmes together collect **$5.59m of repeat sales in 2050**. A positive receipt can be very small. Cumulative producer margin after domestic and foreign programme work is **−$53.46m** through 2050. Sales belong to the national accounts already. A repeat receipt in this scenario does not establish an independently confirmed buyer.

The [cooperation experiment](experiments/partners.json) varies commercial outreach separately from joint public services. It pairs proposed river observations in Türkiye and Syria with Iraqi monitoring, reciprocal language practice in Jordan and technical mentoring in Kenya. These are hypothetical offers.

1. Enter the service, dates, Iraqi units requested per year and the other side’s annual offer.
2. Pair at most one Iraqi unit with each partner unit. If several partners compete for the same activity, divide delivered Iraqi capacity proportionally to the matchable requests. Each Iraqi service unit can be paired once.
3. Attribute the corresponding fraction of existing domestic and imported service costs. These are already funded in the national service account. The model has no budget or verification for the partner’s side. Extra travel, equipment or coordination would require their own funded service inputs.
4. Check what each side delivered, what residents gained and whether a problem improved. The model records the paired activity. It gives no automatic gain in income, exports or water availability for signing an agreement.

To expand Iraqi delivery, change the public service programme or propose a new service with its own costs. To test a commercial relationship, inspect the customer and payment evidence separately.

## Reproduce the calculations

From the planner directory, choose fresh output directories.

```sh
cargo build --release --locked
target/release/cylinder-plan replay 991487 target/opening-progress
target/release/cylinder-plan explore experiments/sharing.json target/compare-sharing
target/release/cylinder-plan explore experiments/partners.json target/compare-partners
target/release/cylinder-plan explore experiments/partners.json target/partner-accounts --case 4
```

The desktop CSV and Parquet exports and browser downloads contain three new accounts. `progress` records annual payments and indicator counts, `outcomes` contains the underlying time series, and `partnerships` distinguishes commercial programmes from joint service allocations. The two scenario fields are `grid.economy.resident_dividend_share` (a fraction, or null for the study) and `grid.economy.cooperation` (a list of agreements). After building WebAssembly, run `node web/check-experiments.mjs` to compare desktop and browser results.
