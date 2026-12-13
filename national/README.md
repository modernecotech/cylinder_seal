# Iraq’s development choices

[Open the development comparison](development/) · [Save the offline reader](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/development/index.html) · [Economic model](../docs/unified-economic-model.md)

## Start with what Iraq has

The model starts with [people and regional capabilities](atlas/REGISTER.md), [national accounts](inputs/anchors.json), [industrial activities](inputs/industries.csv) and [existing commitments](METHODS.md). The proposed Baghdad railway enters once in all plans. A location identifies an activity or a source of evidence. Outcomes cover Iraq.

## Change one choice at a time

| Question | Compare |
| --- | --- |
| What could be developed? | Continuation and diversified investment. Inspect dates from Basra, road material from Baghdad and stays in Babil. |
| Would machines change the business? | Diversified investment and private automation. Compare price, units sold, payroll and electricity. |
| Who owns the gains and losses? | Keep automation fixed. Compare private investors, a citizen fund and a cooperative. Inspect cash income and closing equity separately. |
| Can essential commitments continue? | Select the combined shock and move from 2030 to 2051. Check closures, arrears, public debt and service access. |
| When does infrastructure help? | Compare the same investment under reference conditions and lower grid losses. Inspect customers and exports. The improvement itself has no modelled construction cost. |

The [worked example](development/) follows investment, customers, profit and benefits. The [methods](development/METHODS.md) distinguish measured inputs from assumptions. [Annual results](development/annual.csv) and [business accounts](development/enterprises.csv) supply the numbers.

## Reproduce the comparison

Use Python 3.13 in this directory. No network or external package is required for the development comparison.

```sh
python3 -B .
python3 -B -m development --future grid --year 2035
python3 -B -m development --plan cooperative --future shock --year 2030
python3 -B -m unittest development.test_development
python3 -B -m development --check
```

The [concept and code map](ENGINE.md) identifies the calculation responsible for each flow. The [study catalogue](STUDIES.md) preserves the original experiments, multilingual readers, detailed methods, replay commands and data licences. Use `python3 -B . --profile reference` for the original ordinary-payment ledger.

[Evidence priorities](PROGRAMME.md) · [Original workbench](STUDIES.md#open-the-original-workbench) · [Five-project guide](PROJECT-GUIDES.md) · [Sources](inputs/sources.json)
