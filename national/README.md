# Iraq’s development choices

[Open the development comparison](development/) · [Save the offline reader](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/index.html) · [Economic model](../docs/unified-economic-model.md)

## What could a resident count on without a job?

The [provision comparison](provision/) reads the same national accounts and separates funded services from cash open to every resident. Compare a private firm, mixed ownership, a cooperative and a resident fund at fixed output in a separate experiment. [See the research plan](../docs/economic-principles-and-development-plan.md).

## Follow one transition

The reader opens on **Private · national tasks** and **Public purchases**. Both include the proposed Baghdad railway, protect public salaries and test the same automation and service rules. Only the second plan buys shares for residents. Use the three questions to explore the differences, then change the year.

**Illustrative model results. Household income coverage is incomplete.** Compare scenarios under the same assumptions.

| Question | Where to look |
| --- | --- |
| What does Iraq have? | **Starting assets** compares local employment and electricity access across seven potential sites. Check the [regional evidence](atlas/REGISTER.md) before assuming capacity. |
| What could grow together? | **Buyers & suppliers** follows dates and milk into handling orders. Separate exports and import replacement from sales lost by Iraqi rivals. |
| How can existing commitments continue? | **Finance & risk** compares household savings, loans, public works, pensions and service payments. Try the oil, orders and drought shock. |
| How do people benefit or lose? | **Work & income** traces each group’s annual receipts. Compare 2028, 2033 and 2051 as temporary protection expires. |
| How do people acquire rights? | **Ownership** tracks prices, cash paid to founders, equity, losses and payouts. Try employee purchases, a levy and the temporary contract. |
| What lasts? | **Living conditions** compares income, security, production, public finances, time, heritage work outstanding and habitat. Change ownership or services separately. |

The [worked example](development/) connects the [national results](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/national.csv) to [each business](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/network.csv). The [methods](development/METHODS.md) explain the assumptions. The same reader also preserves **Earlier · Three businesses**, the original comparison including cooperatives and the uncosted grid sensitivity. Each comparison has its own baseline.

## Reproduce the comparison

Use Python 3.13 in this directory. No network or external package is required for the development comparison.

```sh
python3 -B .
python3 -B -m development --future chips --year 2036
python3 -B -m development --plan purchase --future shock --year 2030
python3 -B -m unittest discover -s development -t .
python3 -B -m development --check
```

The [concept and code map](ENGINE.md) identifies the calculation responsible for each flow. The [study catalogue](STUDIES.md) preserves the original experiments, multilingual readers, detailed methods, replay commands and data licences. Use `python3 -B . --profile reference` for the original ordinary-payment ledger.

[Evidence priorities](PROGRAMME.md) · [Original workbench](STUDIES.md#open-the-original-workbench) · [Five-project guide](PROJECT-GUIDES.md) · [Sources](inputs/sources.json)
