# Iraq’s development choices

[Open the development comparison](development/) · [Save the offline reader](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/development/index.html) · [Economic model](../docs/unified-economic-model.md)

## Start with what Iraq has

The model starts with [people and regional capabilities](atlas/REGISTER.md), [national accounts](inputs/anchors.json), [industrial activities](inputs/industries.csv) and [existing commitments](METHODS.md). The proposed Baghdad railway enters once in all plans. A location identifies an activity or a source of evidence. Outcomes cover Iraq.

## Change one choice at a time

| Question | Compare |
| --- | --- |
| What could be developed? | Compare continuation and linked investment. Inspect the milk and date orders that support freight handling in Anbar. |
| Who gains from machines? | Move from linked investment to private automation, then switch to the citizen fund. Check wages, ownership, claims and time. |
| Who carries the transition? | Add income protection. Compare 2028 with 2033. Then add services and check the public works forgone. |
| What can fail? | Check closures and arrears after the oil, orders and drought shock. Test equipment disruption separately. |

The [worked example](development/) connects the [national results](development/national.csv) to [each business](development/network.csv). The [methods](development/METHODS.md) explain the assumptions. The same reader also preserves **Three businesses**, the original comparison including cooperatives and the uncosted grid sensitivity. Each comparison has its own baseline.

## Reproduce the comparison

Use Python 3.13 in this directory. No network or external package is required for the development comparison.

```sh
python3 -B .
python3 -B -m development --future chips --year 2036
python3 -B -m development --plan inclusive --future shock --year 2030
python3 -B -m unittest development.test_development development.test_network
python3 -B -m development --check
```

The [concept and code map](ENGINE.md) identifies the calculation responsible for each flow. The [study catalogue](STUDIES.md) preserves the original experiments, multilingual readers, detailed methods, replay commands and data licences. Use `python3 -B . --profile reference` for the original ordinary-payment ledger.

[Evidence priorities](PROGRAMME.md) · [Original workbench](STUDIES.md#open-the-original-workbench) · [Five-project guide](PROJECT-GUIDES.md) · [Sources](inputs/sources.json)
