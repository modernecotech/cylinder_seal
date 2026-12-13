# Cylinder Seal

Cylinder Seal helps a country explore how its resources, people, knowledge, institutions and capital can develop into a diversified economy that improves human wellbeing, shares the benefits of automation and protects its natural and cultural inheritance.

**[Explore Iraq’s choices from 2027 to 2051](national/development/)** · [Download the offline comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/development/index.html) · [Read the economic model](docs/unified-economic-model.md)

## What could Iraq develop?

Imagine growers reaching export markets through refrigerated packing, builders buying certified road base made from debris, and visitors paying for stays that also fund heritage classes. Each activity needs investment, people, equipment and customers. A sale can pay wages, taxes and lenders. What remains can replace equipment, expand the business or reach its owners.

**National assets and capabilities → investment → enterprises and public services → goods, services and public value → household income, public revenue and ownership returns → reinvestment and better living conditions.**

The [national comparison](national/) follows that cycle through three hypothetical businesses. Start with continuation and diversified investment. Then change automation, hold production technology constant while changing ownership, or test a period of weak orders, drought and lower oil receipts.

In the reference simulation, the three businesses together export about $48 million in 2051. The lower-income group gains about **$0.36 per person that year** compared with continuation. A profitable project can make a small difference when its income is spread across a country. [See how the money reaches households and what can fail](national/development/).

## What is being tested?

- **Implemented** — The Python model connects annual investment, physical production, customers, monthly settlements and household income. The three business cases add competition, loans, ownership claims, losses and reinvestment. [See the calculations](national/ENGINE.md).
- **Assumed** — Business sizes, customer responses, project prices, technology, funding terms and ownership rights are illustrative. The household survey gap remains unresolved. [Inputs and limitations](national/development/METHODS.md) · [Source register](national/inputs/sources.json).
- **Proposed** — A national holding company, a citizen fund, cooperatives, alternative taxes and payment systems are choices to assess separately. Ordinary payments remain available. The records and payment prototypes support audit and experimentation. [Institutional choices](docs/institutional-choices.md).

This is independent scenario work. Results establish neither feasibility nor official approval. Public value such as learning, cleaner surroundings or time for care needs its own evidence. It cannot be spent as cash.

## Read or run

Save the linked HTML file and open it locally. With Python 3.13, run these commands from the repository root.

```sh
python3 -B national
python3 -B national development --plan citizen --future shock --year 2030
python3 -B national development --check
```

[Executive summary](EXECUTIVE_SUMMARY.md) · [Institutional brief](INSTITUTIONAL_BRIEF.md) · [العربية](INSTITUTIONAL_BRIEF_AR.md) · [Pilot design](PILOT_DESIGN.md)

[Published experiments](national/STUDIES.md) · [Companion projects and software](REFERENCE.md) · [Documentation index](DOCUMENTATION_INDEX.md) · [Security](SECURITY.md)
