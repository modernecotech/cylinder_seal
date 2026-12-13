# Who gains when machines do more?

**[Save the current comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/transition/index.html)** and open the saved HTML in a browser. The charts, tables and downloads work offline. Evidence links open online. [Read the results](README.md) or [inspect the calculations](METHODS.md).

## Take one question through the model

1. **Understand Iraq today.** Choose Baghdad, Nineveh or another reporting area. Population comes from the [2024 census groups](../inputs/governorates.csv). Weekly hours among employed people and the share of households reporting uninterrupted public grid service come from the [2023–24 survey](../atlas/LABOUR.md). The local selector changes this evidence alone. Both plans include all 18 areas and the same full proposed Baghdad railway.
2. **Choose a future.** Start with ordinary conditions. Try an import disruption after the first comparison. Both plans encounter the same sequence of external events.
3. **Change a development plan.** The opening pair compares private returns and a citizen fund under the same near-total technical potential and domestic learning. Choose **Essential services** for plan B to see bill coverage. Unused service funds can become dividends. **Copy A into B** gives identical outcomes so you can vary just one selection. The three comparison buttons keep the other selections from A and set a matched pair for the selected question.
4. **See who benefits and what it consumes.** Compare weekly secure time for each group, then look at debt, advances awaiting repayment, income protection and future obligations. Select a measure to chart it. Click the chart, use the year menu or move the slider. **Other futures** compares the same measure, plans and year across six possible worlds. Counts of outcomes have no probability interpretation.
5. **Inspect the evidence.** **Save comparison** downloads a text brief with the selected assumptions, year, annual trajectory, alternatives and links. B minus A is calculated before display rounding. Unknown test scores remain blank on the graph and read “Unknown” in the tables.

## Three checks worth trying

- **Distribution.** Compare the owner and lower-income groups under different uses of the same return. The physical comparison checks five recorded quantities in every year. Identical production can coexist with different household outcomes.
- **Automation.** The [technical settings](TASKS.md) change eligibility, adoption, costs, energy and review together. Follow realised automation alongside paid hours, voluntary contributions, unwanted idle time, care coverage and electricity. The near-total assumption allows every task to be eligible. Funding and physical shortages can still limit deployment.
- **Research.** Compare stagnation and paid partnerships. Follow the first reported materials scores, cell qualification and actual orders. Repeat with cheap imports. [Testing a viable material](INNOVATION.md) can still leave a producer without a customer. The test scores are illustrative, and orders measure new nameplate capacity.

## Edit a different assumption

The page pairs **360 saved national paths** and displays annual measures for 2027–2051. Select **Run your own** to prepare a Python replay. Choose a parameter and add a new value or edit the JSON directly. The example buttons replace the draft edits. **Save replay commands** gives two commands for a POSIX shell. The changes apply to plan B only. Run the commands in the repository’s `national/` directory to calculate the edited path. The browser leaves the published comparison unchanged.

For instance, applying `{"tasks":{"potential":1}}` to the modest plan lets all tasks qualify while keeping its adoption speed and equipment costs. A change to the external events in B means the new pair no longer shares one future. The [model settings](settings.json) and [task specifications](tasks.json) define the available assumptions. Check the [methods](METHODS.md) for units, validity checks and treatment of household time.

## Rebuild the page

From `national/`, with the published [annual data](public.json) in place, run

```sh
python3 -B -m unittest transition.test_explore
python3 -B -m transition.explore --check
```

Omit `--check` to rebuild the standalone page. The validator checks descriptions against the settings, all 9,000 unique year records, numeric fields, missing test scores, trial counts and local cell orders. These checks verify the publication. Validating technology costs, household responses and regional needs requires independent evidence.

## Earlier research

Use the [atlas](../atlas/) for inventories and source coverage, [society](../society/) for broader activity experiments, [coupled](../coupled/) for regional projects and monthly accounting, and [adaptive](../adaptive/) for equipment bids and alternative energy timelines. [Household](../household/), [service](../services/) and [policy](../choices/) studies explore their own controls. Those readers preserve earlier assumptions and use different sets of experiments. Their results should be compared within each study.
