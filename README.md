# Cylinder Seal

**What should Iraq build, who benefits today, and what will the next generation be able to do?**

Cylinder Seal investigates how technology and investment can give everyone more material security, time to choose, opportunities to learn and freedom to create. Iraq is the first application. If a family can keep their home cool for half the cost, do they get a lower bill, a shorter working week or neither? Follow the equipment, money and time to find out.

[Read the review and the plan for the first neighbourhood study](docs/next-national-study.md). It explains what the national figures can tell us, what still needs measuring and when two shared repositories would be useful.

The [national comparison](national/) runs offline with Python 3.13 and its standard library. From the repository root run

```sh
python3 -B national
```

Open `national/output/iraq/index.html`. **Life & production · 2050** compares ten population and household paths under thirteen economic conditions. Start with smaller and larger households. Both have the same population, yet they need different construction programmes. Then try operating only 70% of new facilities. Follow changes in household use, care, learning, culture, production and what Iraq retains from trade. [Inspect the assumptions and run your own case](national/ECONOMY.md).

The annual comparison opens in **constant 2026 US dollars**. Change the price setting to see the original 2024 dollars or the amount paid in each year assuming 4% annual inflation. Run `python3 -B national --audit` after the build to check the published results.

**Test the 20% premise** asks who could obtain the essentials if producing them took one fifth of the available work. Try new buyers, fund shared studios, then change ownership and shift allocation while holding equipment and buyers fixed. [Examine time, income and ownership](national/PURPOSE.md).

**Iraq programmes** compares seven investment strategies, ten futures, two service rules and two resident ownership shares over 2027–2051. Try **Production & trade → Rival matches cost**. Compare each household group's purchasing power with continuation across the transition.

**Limits.** These are illustrative experiments. Prices cover a subset of household costs. Incomes, sector coverage and the inventory of national wealth are incomplete. No joint household access count, optimal strategy or national policy recommendation follows from these results.

- [Principles and alternatives](docs/economic-principles-and-development-plan.md) · [Methods and assumptions](national/ENGINE.md) · [Evidence and verification](STATUS.md)
- [Earlier comparisons and replay](archive/) · [English brief](INSTITUTIONAL_BRIEF.md) · [الموجز المؤسسي](INSTITUTIONAL_BRIEF_AR.md)
- [Research and prototype directory](DOCUMENTATION_INDEX.md) · [Operational software](DEVELOPMENT_GUIDE.md) · [Vulnerability disclosure](SECURITY.md)
