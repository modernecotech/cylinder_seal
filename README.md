# Cylinder Seal

**If a society could meet its needs with one fifth of today’s labour, who would own its productive assets, receive the income and choose how to spend the time saved?**

Cylinder Seal investigates how production, ownership and consumption can support human development as less paid work is needed. Iraq is the first national application. Universal provision and shared productive ownership are a hypothesis to test against private, mixed and cooperative arrangements under the same conditions.

**[Explore provision without wages](national/provision/)** · [Open the offline experiment](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/index.html) · [Economic principles and development plan](docs/economic-principles-and-development-plan.md)

Try **Work & ownership** at 80% automation. Compare the first and twenty-fifth years, then set profit to zero. In **Samawah**, cut opening dollars to zero and see when exporting more pumps helps local water services. Both are hypothetical experiments. The Iraq view uses the national accounts below.

**[Explore Iraq’s choices from 2027 to 2051](national/development/)** · [Download the offline comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/index.html) · [Read the economic model](docs/unified-economic-model.md)

## What could Iraq develop?

**National assets and capabilities → investment → enterprises and public services → goods, services and public value → household income, public revenue and ownership returns → reinvestment and better living conditions.**

The [national comparison](national/) starts with seven proposed businesses across Iraq. A milk chiller in Nineveh and a date processor in Basra buy freight handling in Anbar. When the hub runs out of capacity, buyers pay a foreign supplier. Follow those orders into wages, taxes, returns and next year’s investment.

**Who benefits as work changes?** Compare private ownership with public purchases, employee investment, a tax-funded citizen fund or a temporary share of returns. In the national example, buying shares replaces some lost earnings for lower-income residents. Their income still falls below continuation in 2051. [Follow the payments and the risks](national/development/).

**What must remain secure during the transition?** Check public salaries, pensions, service access and unpaid bills alongside time, heritage and habitat. Household income coverage is incomplete. These are illustrative comparisons.

## How the projects work together

| Project | Contribution to the national comparison |
| --- | --- |
| Cylinder Seal | Compares investment, financing, ownership and who benefits. |
| EcoCollect | Models resource use, material recovery and habitat. |
| OpenSourceRail | Supplies the full proposed Baghdad metropolitan network and its requirements. |
| OpenSourceDataCentre | Supplies equipment and operating costs for automated work. |

Shared checks from **platform-automation** help verify the accounts.

The comparison runs offline with saved inputs and calculations. [See which connections run today and which are separate experiments](REFERENCE.md#how-the-projects-work-together).

## What is being tested?

- **Implemented** — One simulation links customers, competing suppliers, monthly payments and investment to household income, time, services and habitat. [Calculation map](national/ENGINE.md).
- **Assumed** — Business sizes, customer responses, prices, technology, financing and ownership transfers are illustrative. The survey gap between income and spending remains unresolved. [Methods](national/development/METHODS.md) · [Sources](national/inputs/sources.json).
- **Proposed** — Holding companies, citizen funds, cooperatives, tax changes and payment systems are institutional choices. Modelling a distribution grants no entitlement. [Institutional alternatives](docs/institutional-choices.md).

## Read or run

Save the linked HTML file and open it locally. With Python 3.13, run these commands from the repository root.

```sh
python3 -B national
python3 -B -m national.provision
python3 -B national development --plan purchase --future shock --year 2030
python3 -B national development --check
```

[Executive summary](EXECUTIVE_SUMMARY.md) · [Institutional brief](INSTITUTIONAL_BRIEF.md) · [العربية](INSTITUTIONAL_BRIEF_AR.md) · [Pilot design](PILOT_DESIGN.md)

[Published experiments](national/STUDIES.md) · [Companion projects and software](REFERENCE.md) · [Documentation index](DOCUMENTATION_INDEX.md) · [Security](SECURITY.md)
