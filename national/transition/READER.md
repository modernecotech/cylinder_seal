# Who gains when machines do more?

For the wider [national development comparison](../development/), start with investment and ownership. This study isolates compensation and repayment schedules.

**[Save the work and ownership comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/index.html)** and open the saved HTML in a browser. The charts, tables and downloads work offline. Evidence links open online. [Read the results](README.md) or [inspect the calculations](METHODS.md).

## Take one question through the model

1. **Understand Iraq today.** Choose Baghdad, Nineveh or another reporting area. Population comes from the [2024 census groups](../inputs/governorates.csv). Weekly hours among employed people and the share of households reporting uninterrupted public grid service come from the [2023–24 survey](../atlas/LABOUR.md). The local selector changes this evidence alone. Both plans include all 18 areas and the same full proposed Baghdad railway.
2. **Choose a future.** Start with ordinary conditions. Try an import disruption after the first comparison. Both plans encounter the same sequence of external events.
3. **Change a development plan.** The opening pair compares two payment schedules in 2028 under a citizen fund, near-total technical potential and domestic learning. Plan A repays public capital first. Plan B prioritises compensation after operations. **Copy A into B** gives identical outcomes so you can vary one selection. Use **Ownership**, **Automation** or **Research** to compare another pair. The automation and research comparisons use capital first for both plans.
4. **See who benefits and what it consumes.** Compare weekly secure time for each group, then look at debt, advances awaiting repayment, income protection and future obligations. Select a measure to chart it. Click the chart, use the year menu or move the slider. **Other futures** compares the same measure, plans and year across six possible worlds. Counts of outcomes have no probability interpretation.
5. **Inspect the evidence.** **Save comparison** downloads a text brief with the selected assumptions, year, annual trajectory, alternatives and links. B minus A is calculated before display rounding. Unknown test scores remain blank on the graph and read “Unknown” in the tables.

## Follow an income loss through the transition

With ordinary conditions selected, compare the 2028 **Compensation shortfall** and **Unrecovered advances** charts. The shortfall falls from $7.41bn to zero in plan B. Public advances awaiting repayment rise from zero to $8.42bn. Use **Lower income** and **Carers** to see how secure time changes for each group. A fully paid target can still leave households worse off than they were in 2027.

**Income protection** above the controls sets both plans to B’s distribution, near-total automation and domestic learning. These are the technology and research settings used for the seven [schedules](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/schedules.json). Selecting a different schedule sets those assumptions for that plan. Changing the technology or research away from this pair resets its schedule to capital first.

The **Can households get through the transition?** table compares all seven schedules using the chosen future and B’s distribution. Select a schedule to compare it with capital first, or its low point to see the year with the least secure time for lower-income adults. The table shows the cumulative protection target and shortfall alongside peak and closing advances. “Years behind” compares each year with the same future without new automation spending. Both paths retain earlier AI use. The chart menu adds fifteen measures when both plans use near-total automation and domestic learning, including the lower-income and carer reference paths, disposable incomes, bridge funding, payments and balances.

Try **Import disruption** and **Combined shocks** before relying on a recovery in later years. Check the other national accounts even if repayment and compensation are complete.

**Test the power rule.** Choose the higher-population future. Compare **Protection first** with **Share new power** in 2051. Look at additional power, electricity shortfalls for other users, released hours and service access. Both plans have the same new generation. The comparison changes who may use it. The time benchmark in the table always uses the original electricity allocation and no new task equipment. [Check the separate power comparison](power.csv) to hold electricity access constant instead.

## Three other checks worth trying

- **Distribution.** Compare the owner and lower-income groups under different uses of the same return. The physical comparison checks five recorded quantities in every year. Identical production can coexist with different household outcomes.
- **Automation.** The [technical settings](TASKS.md) change eligibility, adoption, costs, energy and review together. Follow realised automation alongside paid hours, voluntary contributions, unwanted idle time, care coverage and electricity. The near-total assumption allows every task to be eligible. Funding and physical shortages can still limit deployment.
- **Research.** Compare stagnation and paid partnerships. Follow the first reported materials scores, cell qualification and actual orders. Repeat with cheap imports. [Testing a viable material](INNOVATION.md) can still leave a producer without a customer. The test scores are illustrative, and orders measure new nameplate capacity.

## Edit a different assumption

The page compares **540 distinct national paths** and displays annual measures for 2027–2051. The original 360 include the 30 capital-first paths used again in the schedule comparison. Six more schedules add 180 paths. Select **Run your own** to prepare a Python replay. Choose a parameter and add a new value or edit the JSON directly. The example buttons replace the draft edits. **Save replay commands** gives two commands for a POSIX shell. Each command includes its schedule. Draft edits override the corresponding settings in B only. Run the commands in the repository’s `national/` directory to calculate the edited path. The browser leaves the published comparison unchanged.

For instance, applying `{"tasks":{"potential":1}}` to the modest plan lets all tasks qualify while keeping its adoption speed and equipment costs. A change to the external events in B means the new pair no longer shares one future. The [model settings](settings.json) and [task specifications](../engine/technology/tasks.json) define the available assumptions. Check the [methods](METHODS.md) for units, validity checks and treatment of household time.

## Rebuild the page

From `national/`, with the published [annual data](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/public.json) and [schedules](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/schedules.json) in place, run

```sh
python3 -B -m unittest transition.test_explore
python3 -B -m transition.explore --check
```

Omit `--check` to rebuild the standalone page. The validator checks descriptions against the settings, the complete set of 13,500 distinct annual records, numeric fields, missing test scores, trial counts and local cell orders. It checks the common capital-first paths against the original data, identical no-new-automation reference values and compensation against its target. These checks verify the publication. Validating technology costs, household responses and regional needs requires independent evidence.

## Earlier research

Use the [atlas](../atlas/) for inventories and source coverage, [society](../society/) for broader activity experiments, [coupled](../coupled/) for regional projects and monthly accounting, and [adaptive](../adaptive/) for equipment bids and alternative energy timelines. [Household](../household/), [service](../services/) and [policy](../choices/) studies explore their own controls. Those readers preserve earlier assumptions and use different sets of experiments. Their results should be compared within each study.
