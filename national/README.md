# Iraq’s national choices

[Project overview](../README.md) · [Economic principles](../docs/economic-principles-and-development-plan.md) · [Evidence and limits](../STATUS.md) · [Next study](../docs/next-national-study.md)

If you downloaded **iraq-national-choices**, unzip it and open `index.html`. Otherwise, use Python 3.13 to build the comparison from the top folder of this repository.

```sh
python3 -B national
```

Open `national/output/iraq/index.html` in a browser. The comparison runs offline with no extra packages or database. The build uses four workers by default. Use `python3 -B national --jobs 1` if memory is limited.

## Life & production · 2050

**Does building a school mean children can attend it?** Try this first.

1. Keep **Births fall 1% annually** and **2050** selected.
2. Compare **Service demand and shared factories** with **Same plan with 70% operating capacity**.
3. Look at how many schools were built. Then check the value of household purchases and public services per person. The construction totals are similar, but fewer facilities can serve people in the second case.

The [annual model](ECONOMY.md) starts from an illustrative 2026 economy. Try ten population and household scenarios under thirteen sets of economic conditions. Open **Which purchases warrant investigation this year?** and select a possible input beside a buyer. The resource list covers 75 potential local supplies.

The screen opens in **constant 2026 US dollars**. You can also see the original 2024 prices or the amount paid in each year assuming 4% annual inflation. This setting applies only to this tab.

## Test the 20% premise

**Who gets the essentials when there is less paid work?** This [experiment](PURPOSE.md) follows 100 imaginary residents over 25 years. One bundle represents one person’s annual needs.

1. Set **Universal provision** to **No prior claim**. Change **Work allocation** from **Shorter shifts** to **Fewer shifts**.
2. Check what workers, unpaid carers and owners can claim. Now try **One bundle** under **Universal provision**. What must people give up to cover everyone?
3. Change **Which orders to take**. See how much work goes into earning the foreign currency needed to keep the machines running. Try funding shared studios as well.

## Iraq programmes · 2027–2051

**Does a longer equipment life leave families better off?** The [programme model](ENGINE.md) starts with Iraq’s [opening accounts](inputs/OPENING.md) and follows production and payments month by month.

1. Choose **Export industries**, **70% of new assets** and **2035**.
2. Under **Conditions**, switch between **Software offer** and **Offer + longer life**. The overseas price assumptions stay the same while equipment replacement changes.
3. Compare how much each income group has left after paying for the model’s basic basket. The **Continuation** case shows what happens if the existing programme carries on. Now change only **Resident claim**.

| Question | What to look for |
| --- | --- |
| Can families afford more? | Income, prices and the share of the basket covered independently of work |
| What will the next generation inherit? | Working assets per person, overdue replacements, reserves and debt |
| What can Iraq do for itself? | Training, repairs, care, food saved and cultural visits |
| Can it do more with less? | Costs, equipment life and how factories adapt when competitors improve |
| Who benefits? | Gains and losses when service funding or ownership changes |
| What does trade pay for? | Foreign earnings, imports that could not be funded and the cost of upkeep |

The programme uses its own constant dollars. A zero can mean that a programme provided nothing that year. A missing measure of service quality, access or environmental damage remains unknown. Each experiment has its own accounts, even when the population assumptions match.

## Save a case and check your results

In **Life & production**, choose **Download selected terms**. Save `iraq-terms.json` in the repository’s top folder, then run the following command there.

```sh
python3 -B national --economy --terms iraq-terms.json
```

| What you want to do | Command from the repository root |
| --- | --- |
| Try falling births in 2035 with the supplied investment assumptions | `python3 -B national --population recent --year 2035` |
| Follow one community through the work experiment | `python3 -B national --purpose` |
| Check the published files after a full build | `python3 -B national --audit` |
| See all available settings | `python3 -B national --help` |

The full build saves the work comparisons in `national/output/iraq/possibilities.csv`.

## Inspect one path

```sh
python3 -B national --plan production --future rival --year 2038 --rights limited --ownership 0.7 --out national/output/audit
```

Choose a new output directory for each run. The command prints the selected year and exports every year and month. Follow applications, firms, supplies, equipment, transfers, households and regions. Add `--rail 2032` to test a rail order or `--automation 0.5` to make half of the tasks eligible for automation. The [scenario file](iraq/design.json) lists the starting assumptions, costs and timing of shocks.

The [archive](../archive/) preserves the original interactive studies. Their prices, investment rules, income definitions and treatment of foreign finance differ from the current comparison.
