# Iraq’s national choices

What can Iraq produce and improve, and how does that change life for different households? The [current model](ENGINE.md) starts with the [opening accounts](inputs/OPENING.md), with all optional proposals off. It follows investment, monthly production and settlement for 25 years.

From the repository root run `python3 -B national` and open `national/output/iraq/index.html`. Python 3.13 needs no packages, network, database or external projects for this comparison. The full build uses four workers by default. Use `--jobs 1` to reduce memory use.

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

The [archive](../archive/) preserves both supplied readers and the earlier seven-business and provision studies. Their prices, mandatory rail schedule, income definitions and external financing treatment differ. Their results are separate comparisons.
