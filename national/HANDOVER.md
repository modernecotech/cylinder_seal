# How Iraq can protect income while paid hours fall

[National timeline](../docs/iraq-worker-transition.html) · [21 national runs](../docs/data/iraq-worker-cases.csv) · [Every month](../docs/data/iraq-worker-monthly.csv) · [Annual funding and FX](../docs/data/iraq-worker-annual.csv) · [Governorate totals](../docs/data/iraq-worker-regions.csv)

**The unit of analysis is Iraq.** Every month uses the full population, national payroll, hours of work, delivered production and foreign accounts of that simulation. There is no sample size, household multiplier or list of fictional jobs. A run with fewer residents uses its own demographic path. Payroll and orders change inside the [national settlement](SETTLEMENT.md).

The managed transition covers 48,671,649 residents in 2027 and 64,492,848 in 2050. That represents 16.47 billion resident-months over 24 years. The model carries unrounded population estimates through the accounts. Every resident has the same claim on the common order from the first month, including people who have never worked. Care costs remain a separate entitlement. Total incomes can differ.

## What the national bill looks like

| National run | Cumulative protection, $bn equivalent | Due in December 2050, $bn equivalent | Continuous financial coverage without further support through 2050 |
| --- | ---: | ---: | --- |
| Complete additional baskets shared by net time saved | 1,465.36 | 0 | From March 2050 |
| Minimum and usable services only | 1,830.90 | 3.46 | Still pending |
| Count all additional orders in the taper | 1,404.53 | 0 | From March 2049 |
| Half taper | 1,646.16 | 1.57 | Still pending |
| Half the potential buyers | 1,639.17 | 0.24 | Still pending |
| No additional family deliveries | 1,619.27 | 2.59 | Still pending |

Payments use existing IQD. Dollar equivalents use the model’s fixed 1,300 IQD per dollar. They are domestic transfers, separate from the foreign equipment loan. The annual bill peaks at $116.82 billion equivalent in 2038. The rise reflects both the number of hours lost and the earnings attached to those hours. Protection follows prior realised pay, which can increase sharply when rising private earnings are spread over fewer hours. The result is sensitive to that assumption.

The managed run pays about $1.465 trillion equivalent over 2027–50. Only $57.59 billion can be attributed to the separately tracked food-processing gains. The remaining $1.408 trillion draws on other producer liquidity. A positive balance in a consolidated account cannot demonstrate that every individual employer could pay. A national insurance pool, its collection rules and enforceable rights would be necessary for this arrangement.

In the no-new-buyers case, protected inputs require another $655.371 million of FX in January 2050. That run stops and the scenario file leaves the unavailable results blank. The other 20 cases produce 480 annual records.

## What changes when hours disappear

The model starts with **9.74 million full-time equivalents of paid work**. One equivalent represents 1,600 annual hours. The December 2050 figure is 4.35 million. Several people can share that work, so the number of employed or displaced individuals cannot be inferred from these figures.

1. The [production model](iraq/life/productivity.py) schedules equipment before it operates. Service contracts, grid operation and maintenance require hours. A planned saving cannot trigger payment.
2. Compare previously funded private hours with the new workload. Remove voluntary reductions and unfunded vacancies. Only previously paid hours lost within the net private saving can enter protection. Public employees retain their existing salary appropriation. The accounts show public hours reassigned to services, salary arrears and pension arrears separately.
3. Value newly lost work at the preceding month’s full private payroll per paid equivalent in real terms. Add that amount to the national insured earnings balance. Returning work reduces exposure and insured earnings proportionally. The transfer rate controls take-up when funded work reopens.
4. Record paid learning within the protection bill. The default assigns six months of learning support to new losses. The comparison with zero take-up changes the use of the payment. The model has no evidence for a separate productivity bonus from completing a course.
5. Index the remaining insured earnings to current prices. Reduce protection by the selected fraction of the real improvement in common provision since the hours were lost. Preserve the remaining basic gap up to the insured loss. There is no calendar expiry. A shock can reopen payments.

The annual comparison uses paid hours throughout Iraq. It cannot identify which specific worker accepted a transfer or received a promotion. Individual payroll histories, consent, insurance decisions and benefit appeals would require administrative records. The model uses the full underlying household accounts to allocate existing wages and preserve care eligibility. Their national totals must reconcile each month.

## Domestic provision and regional access

Each resident’s common order combines the basic domestic delivery and a share of additional delivered output. A purchase rebate cannot lower the next basic entitlement. The [issuer](iraq/life/issuance.py) clears the basic order and old claims first. It records each additional delivery once.

Divide each additional category’s actual sales by its positive share of the basket. The smallest ratio gives the value delivered in the complete mix. If a required category is missing, the complete additional value is zero.

```text
net hours share  = max(0, saved hours − operating and maintenance hours) / gross work hours
shared output    = complete additional value × net hours share
common IQD       = (basic delivery + shared output) × 1,300,000,000 / population
```

Delivery values here use millions of model dollars. The sharing formula is a policy choice. The remainder is elective spending. Current deliveries, care, old claims and elective spending must reconcile to recorded issuance. There is no second cash credit on a purchase already settled by delivery.

**The December 2050 common order of 3,723,480 IQD contains only 245,830 IQD of basic delivery.** The remaining 3,477,650 IQD depends on additional production, demand and a 97.1% net saving of hours. Those assumptions are exceptionally ambitious. The [scale review](../docs/iraq-calibration.md) explains the evidence limits.

The 18 areas in the [national geographic file](inputs/governorates.csv) cover 46,118,793 residents at the 2024 census anchor. Each area keeps its census population share as the national population changes. This is the repository’s geographic resolution. Regional migration and differing growth rates remain unknown.

The audit checks every area against its own price and service terms. The basic test excludes extra orders, earned income, support and dividends. A delay beyond the agreed waiting period or a failed quality check removes the service value. Missing basic orders and physical food or clothing shortages prevent a pass. A 25% premium in Nineveh or a 30-day wait against seven agreed days in Anbar produces 288 months with a local shortfall even when national financing clears.

The provision benchmark for lost work uses the prior month’s real delivery in each area, weighted by newly exposed hours and continuing protection. The model uses census shares for regional exposure because regional employment loss records are absent. The taper uses the positive real improvement repriced locally. Its rate ranges from zero to one. The national account does not establish that every individual received their due.

`financial_from` requires all regions and all protected orders to pass continuously through December 2050. `independent_from` also requires no further protection payments or outstanding claims. A blank means the condition was not sustained. Even when both tests pass, **physical access remains unverified**. The reference assumes the national price and service amount where local information is absent. National public care meets only 17.2% of modelled need in 2050. [Field verification](FIELDWORK.md) remains necessary.

## Funding, ownership and two currencies

After imports, operating bills, capital orders, loan service, payroll reserves and prior claims, available opening producer cash first pays outstanding worker rights, then protection and finally voluntary personal FX sales. A missed claim carries forward. Public salary and pension arrears retain their own Treasury accounts.

The gain account starts with savings on actual processed output after servicing and replacement. It deducts price benefits at checkout, checks available settled earnings and matches renewal, worker protection, the resident return and paid public projects once. The common return is paid the following month. `gain_dividend_m` is included in `distribution_m`. The dividend never determines basic eligibility.

The 2024 national FX inputs use World Bank World Development Indicators for Iraq. [Personal remittances received](https://data.worldbank.org/indicator/BX.TRF.PWKR.CD.DT?locations=IQ) totalled [$696.3 million](https://www.analyzeit.si/data/iraq/personal-remittances-received-current-usd). That already includes [$631.8 million](https://statisticsoftheworld.com/series/WB.L.WDI.BX.TRF.PWKR.CD.A/iraq) of [personal transfers](https://data.worldbank.org/indicator/BX.TRF.PWKR.CD?locations=IQ). Following the [series definition](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/BX.TRF.PWKR.CD.DT), the $64.5 million difference serves as the employee-compensation proxy. Receipts can include transfers in kind. Treating the full amount as available currency and holding 2024 receipts constant over the simulation are assumptions.

The run starts with zero recorded private FX and no voluntary sale instructions. Gross inflows accumulate to $16.7112bn before any private foreign spending. Private outflows and opening deposits are unknown, so this balance describes the simulated account only. A sale can draw on previous savings. It reduces the private balance, credits IQD once at the model rate and adds only actual dollars acquired to available national FX. With all new receipts offered, the dealer purchases $16.6532bn over the simulation. Unfilled orders leave the FX with its owners. There is no guaranteed reverse conversion.

Exporter receipts already enter national exports. Deduct direct imported inputs after local replacement and selling fees. The account matches positive net collections to existing payroll first and records the remaining balance. This is an attribution of consolidated proceeds. It creates neither another sale nor additional digital IQD.

## Reproduce the whole country

```sh
python3 -B national --handover --year 2038
python3 -B national --handover --out iraq-transition
python3 -B national --economy --terms iraq-transition/terms.json --out iraq-replay
python3 -B scripts/worker_transition.py --check
```

The single-case JSON shows `december_iraq`. The four monthly ledgers are joined on year and month, with a separate regional detail.

| Ledger | National quantities |
| --- | --- |
| `worker_roles` | Paid work, public and private pay, released and returning hours, learning, reassignment and insured earnings |
| `resident_provision` | Population, common order, care, ordinary spending, wallet balances, unmet needs and access |
| `transition_support` | Indexed loss, prior rights, taper, employer funds, paid support and unpaid obligations |
| `personal_fx` | Opening USD, employee compensation, transfers, offers, settled sales, IQD received and retained USD |
| `regional_provision` | All 5,184 area-months, population, local quote, service access, waiting assumptions and costs |

Single-case tables use the `programme_` prefix. The full build includes the same ledgers, `handover_monthly.csv`, `handover_fx.csv`, `handover_terms.json` and `handover.html`. The full audit replays them. The [generator](../scripts/worker_transition.py) writes the four published CSVs and offline reader. The annual table gives December stocks, monthly per-resident IQD in December, annual hours and annual flows. Monetary columns ending in `_m` are millions of model dollars except explicit IQD columns.

The terms reject partial-population inputs. Set `policy.handover.share_basis` to `balanced`, `minimum` or `all`. Set `convert_share` for a national offer rate or supply dated aggregate sale requests in millions of USD using `fx_sales_m`. The dated requests replace that month’s standing instruction. Run `node scripts/check_handover.cjs` with Playwright and Chromium to check offline navigation.
