# Can a free city create lasting demand for Iraqi businesses?

The [national comparison](../NATIONAL_RECORD.md#a-free-city-with-its-own-airport) asks what reaches Iraq when international buyers finance a new city, establish businesses and bring customers through its own airport. The relevant test is what happens after the last property is built. All amounts below use constant 2024 US dollars.

The experiment treats the city as part of Iraq, with no tax or duty on its direct transactions. Iraqi workers and companies can supply it from outside the zone. There is no tax rebate, public construction guarantee or automatic grant of digital IQD to investors. The assumed exemption has no estimated effect on demand. The project proposes a policy experiment and makes no claim about existing law, land availability or investor commitments.

## What happens each month

1. **Protect existing orders.** Start with the [six-month equipment credit case](FOREIGN_EXCHANGE.md). After residential, public, industrial, ordinary investment and venture orders, the city can use spare staffed capacity. It also needs electricity that would otherwise be curtailed, available water and an existing payroll sufficient for the labour component. Strict import restrictions stop the city order. City receipts arrive after the current month’s loan decision.
2. **Accept foreign investment against new work.** In 2032 investors start a $1,200m airport over at least 36 months. They also order $12m of water storage. From 2032 to 2039 buyers request 2,000 new homes at $150,000 each and 150 business premises at $1m each per year. Prices represent construction cost. The model scales each month’s package to what can actually be built. Missed property orders lapse. Unfinished airport and storage work carries forward. Contracts measure equivalent units and can be fractional. The new properties do not reduce the housing shortage for resident households.
3. **Deliver utilities.** Each $1m of local supplier invoices requires 0.4 GWh and 2,000 m³ of water in this example. At the national water withdrawal limit, the city can draw from a 600,000 m³ store filled in earlier months. The store starts empty, becomes usable in the month after it is fully paid for, and has no assumed losses. Water leaves the national supply once, at abstraction. The operator tracks consumption and storage separately. These assumptions need local engineering estimates.
4. **Open for business.** The airport can open in January after full funding. Each completed business site from prior years is assumed occupied and able to attract up to 600 visits at $650 each and $250,000 in annual orders from overseas clients. The airport can handle 600,000 such arrivals per year. These are assumed additional customers, with no diversion from other Iraqi destinations or export orders. Annual demand is spread evenly across months.
5. **Pay for operations.** Give operating suppliers priority over new city construction. Imported supplies cost 20% of sales. Iraqi variable costs take 60%, split between produce (one fifth) and services (four fifths). Another $4m each operating month pays local airport and utility providers. If achievable sales cannot cover all three, commercial service is suspended for that month. All surplus goes abroad. The model omits preservation costs while closed, financing returns during construction, long-term replacement and the expense of reopening. A real operator would need a funded plan for those costs.
6. **Trace the local benefit.** The model assigns 30% of Iraqi supplier invoices to work within existing voluntary paid shifts. It attributes that amount to payroll already recorded. It never adds another wage, job or consumption entry. Contractors’ receipts enter the consolidated Iraqi producer account. They can affect later investment, prices and production. No fixed multiplier or additional digital IQD follows a foreign purchase.

## Follow the money

| Entry | 2032–39 construction | 2050 operations |
| --- | ---: | ---: |
| Foreign equity paid in | $4,812m | $0 |
| Foreign customer receipts | Excluded from this column | $690m |
| Imported equipment or supplies | $1,684.2m | $138m |
| Iraqi supplier receipts | $3,127.8m | $462m |
| Of which attributed payroll | $938.34m | $138.6m |
| Remitted operating profit | $0 | $90m |
| Direct contribution to GDP | $3,127.8m | $552m |
| Direct net FX inflow | $3,127.8m | $462m |

The first column isolates building invoices, even when business operations have started. In the second column, 600,000 visits bring in $390m and 1,200 business sites generate another $300m. Iraqi suppliers receive $82.8m for produce, $331.2m for other services and $48m for airport and utility operations.

Foreign contributions finance construction. The national accounts include work performed as investment and deduct imported equipment. They record foreign customer purchases as exports, subtract their imported inputs and charge remitted profit to the foreign cash account. A transfer of an existing title, land appreciation or a loan draw cannot create GDP. The experiment does not model resales, repatriation of equity at exit, cross-border movements of residents or financial returns on the stock of real estate.

## Compare outcomes in 2050

| Case | Airport first available | Operating months in 2050 | Overseas sales | Iraqi suppliers | Change in national GDP | Change in household purchases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| With water storage | 2035 | 12 | $690m | $462m | +$641m | +$129m |
| No water storage | 2037 | 8 | $341m | $237m | +$264m | +$57m |
| One quarter of customer spending | 2035 | 0 | $0 | $0 | −$160m | −$26m |

The last two columns compare each complete national run against the same population, automation and borrowing terms without a city. They already include direct city output and changes elsewhere in the economy. Adding those columns to city sales would double count the effect. In the first case the national GDP difference is about 0.02% of the comparison economy in 2050. In 2032, household purchases are $47.55m lower even as GDP rises. Scarcer spare capacity affects the next retail price.

Under weak sales the airport would attract only $172.5m a year at full occupancy. With 20% of receipts available for $48m of operating costs, annual sales of $240m are needed for continuous service under uniform demand. Construction still goes ahead in this stress case. The result illustrates the risk of building before securing enough customers.

An actual investment decision would need independent evidence of airline commitments, occupancy and repeat demand. It would also need to price land, utility connections, public services, displaced domestic business and income forgone through exemptions. A boundary arrangement should specify how goods enter the wider Iraqi market. Transparent titles, beneficial ownership, worker protections and a way for neighbouring communities to resolve disputes matter alongside the financial accounts.

## Run and change the experiment

From the repository root, select a fresh output directory.

```sh
python3 -B national --economy --terms national/iraq/life/free_city.json --out national/output/city-run
python3 -B scripts/render_readme.py --check
```

[Scenario inputs](iraq/life/free_city.json) · [City settlement](iraq/life/free_city.py) · [Monthly national settlement](iraq/life/settlement.py) · [Reconciliation checks](iraq/audit.py) · [Annual outcomes for all three experiments](../docs/data/iraq-free-city.csv)

Use `programme_free_city.csv` for receipts, construction, suppliers, imports, remittances, water and equipment use. Join `programme_foreign_account.csv`, `programme_domestic_account.csv` and `programme_transactions.csv` by year and month. The five city entries on the foreign statement are components of the corresponding national totals. Equity is already in net financing. Use `national.csv` for annual balances. Amounts ending in `_m` are USD millions unless the column names another currency. Amounts ending in `_bn` are USD billions.

Edit `policy.free_city` in a copy of the inputs. For the seasonal test set `storage_mm3` and `storage_cost_m` to zero. For the weak sales test set `visitor_usd` to 162.5 and `overseas_usd_per_firm` to 62500. Remove `free_city` to reproduce the original credit case. [Regenerate the charts and annual CSVs](../scripts/render_readme.py) with `python3 -B scripts/render_readme.py`.
