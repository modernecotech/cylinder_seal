# Iraq’s national choices

What could Iraq produce and improve, who could use it and what would people have time to do?

From the repository root run `python3 -B national` and open `national/output/iraq/index.html`. Python 3.13 needs no packages, network, database or external projects for this comparison. The full build uses four workers by default. Use `--jobs 1` to reduce memory use.

**Life & production · 2050** begins with a synthetic 2026 opening. Compare ten population paths under thirteen conditions, including the supplied investment case. Change household size, demand for services, operating capacity and access to markets. Select a buyer to see which of the 75 resource opportunities merit investigation. The [domestic accounts](ECONOMY.md) explain the connections, assumptions and unknowns.

The reader uses **constant 2026 US dollars** for the annual economy. The other price settings show the source dollars and the cost in each year at 4% annual inflation. The programme and work experiments have their own units. After a full build, run `python3 -B national --audit` to verify the published files. See [the proposed next study](../docs/next-national-study.md).

Run `python3 -B national --population recent --year 2035` for the supplied investment rules with falling births. Use **Download selected terms** in the reader to repeat a different case with `python3 -B national --economy --terms iraq-terms.json`. The annual economy and monthly programmes use the same population and household path. Keep their accounts separate.

**Test the 20% premise** compares the same productive capability under different ownership, provision and work rules. The [physical experiment](PURPOSE.md) tests whether competitive orders can pay for replacement, how much effort remains and what new opportunities the proceeds could fund. Its 100 people are hypothetical. Use `python3 -B national --purpose` for one path. The full grid is in `possibilities.csv`.

**Iraq programmes** starts with the [opening accounts](inputs/OPENING.md) and follows monthly production and settlement for 25 years. The [programme model](ENGINE.md) tracks partial cash and service outcomes separately from the physical experiment. The reader also compares each group's cash after the basket with continuation through the selected year.

| In the reader | What to compare |
| --- | --- |
| Living standards | Cash, the delivered basket, purchasing power and the share covered independently of employment |
| National wealth | Active programme capital per person, unrenewed assets, reserves and debt |
| Capability | Training, repairs, care, food saved, cultural visits and qualified exports |
| Efficiency | Charges, renewal and the next use of local capacity when competitors improve |
| Distribution | Change service funding and resident rights while holding the investment mix constant |
| Exchange | Direct net receipts, national trade, failed imports and the cost of upkeep |

A reported zero can mean no activity in that programme. Unknown household access, health outcomes, skills retained, ecological quality and detailed sector demand stay unknown. No result establishes adequacy. [See the economic principles](../docs/economic-principles-and-development-plan.md).

For a distribution comparison choose **Export industries**, **70% of new assets** and **2035**. Switch between **Software offer** and **Offer + longer life** to isolate a change in the capital replacement cycle. Both assume the same foreign price path. Then change only the resident claim.

## Inspect one path

```sh
python3 -B national --plan production --future rival --year 2038 --rights limited --ownership 0.7 --out national/output/audit
```

Use a new output directory. All years and months of the selected path are exported, with the requested annual record printed. Trace applications, firms, supply, equipment, transfers, household groups and regions by year. Use `--rail 2032` for an optional order. Use `--automation` to vary task eligibility. `--help` lists all values. No candidate is mandatory. The [scenario file](iraq/design.json) gives initial weights, costs and shock timing.

The [archive](../archive/) preserves the original interactive studies and earlier comparisons. Their prices, investment rules, income definitions and external financing treatment differ.
