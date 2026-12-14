# Cylinder Seal

**If Iraq could provide everyone with the essentials using just 20% of the available working hours, who would benefit from the time saved?**

Cylinder Seal is an open research project and an interactive economic simulator. Iraq is its first case study. It asks how a country can use technology and investment to give everyone a secure living and more freedom to learn, create, care for others or start a business.

Imagine a factory that can make the same number of air conditioners in half the time. Families could pay less to cool their homes. Staff could work shorter weeks. Owners could earn more. The factory could also sell abroad and pay for better machinery. **Who makes that choice, and who shares the gains?**

[Try the simulator](#try-the-simulator) · [Explore the three experiments](#three-questions-to-explore) · [Read the research plan](docs/next-national-study.md) · [الموجز المؤسسي](INSTITUTIONAL_BRIEF_AR.md)

![The Iraq simulator showing population, household purchases and public services per person, and new homes completed in one 2050 scenario](docs/images/iraq-simulator.png)

*One possible 2050 under the assumptions shown. The $40,150 figure is the average annual value of household purchases and public services per person, in 2026 US dollars.*

## How many homes would Iraq need?

Suppose Iraq has **64.49 million residents in 2050**. Changing just the average number of people who share a home changes the building programme by about **4.4 million homes**.

| People per household in 2050 | Households in 2050 | New homes built from 2027 to 2050 |
| ---: | ---: | ---: |
| 3.5 | 18.4 million | 13.3 million |
| 4.0 | 16.1 million | 10.8 million |
| 4.5 | 14.3 million | 8.9 million |

Try it in **Life & production · 2050**. Keep **Service demand and shared factories** selected. Switch between **Smaller households** and **Larger households**. The model accounts for existing homes, restorations and homes taken out of use. See how much investment remains for schools, factories and places to spend time together.

## Try the simulator

**Download a ready-made copy.** Sign in to GitHub and open the [recent builds on main](https://github.com/modernecotech/cylinder_seal/actions/workflows/ci.yml?query=branch%3Amain). Choose a successful run that lists **iraq-national-choices** under **Artifacts**. Download it, unzip it and open `index.html` in your browser.

**Build it yourself.** With Git and Python 3.13 installed, run the commands below. If you already have the repository, run just the last command from its top folder.

```sh
git clone https://github.com/modernecotech/cylinder_seal.git
cd cylinder_seal
python3 -B national
```

Open `national/output/iraq/index.html`. The simulator works offline with Python’s standard library. The [reader guide](national/README.md) explains how to change assumptions and save your own case.

## Three questions to explore

One idea runs through all three experiments. Could lower prices, shared ownership and reliable public services give people access to essentials even when they have little paid work? A lasting improvement would also leave the next generation with useful skills, working equipment and healthy land and water.

### What could people in Iraq afford and enjoy?

[Life & production · 2050](national/ECONOMY.md) compares ten population and household scenarios under thirteen economic conditions. Follow housing, education, care, culture and industry. Try running new facilities at 70% capacity and see what people lose even when construction finishes on schedule.

Explore 60 lines of goods and services and 75 potential local resources. Each resource still needs evidence of usable supply. There is no national export ceiling. Sales depend on winning customers, competing on cost and delivering orders. Check what Iraq retains after imported inputs and selling costs.

The figures open in **constant 2026 US dollars**. Switch to the original 2024 dollars or each year’s prices. The conversion assumes 4% annual inflation, including the two years from 2024 to 2026.

### Could everyone share the benefits of automation?

[Test the 20% premise](national/PURPOSE.md) follows an imaginary community of 100 people. Can they meet their needs and earn enough abroad to replace equipment? Keep the machines and buyers the same. Change who owns the equipment and who gets paid shifts. Check what happens to someone who spends the week caring for a relative.

### Which investments help families through the transition?

[Iraq programmes · 2027–2051](national/ENGINE.md) compares seven investment strategies across ten possible futures. Change how essential services are funded and how much of the new investment residents own. See which groups have more left after paying for a basic basket of goods and services, and which fall behind.

## What we still need to learn

These scenarios illustrate what could happen under different assumptions. Each experiment keeps its own accounts, so their totals cannot be added together. We still lack the evidence to say which families receive every essential service, how good those services are or which plan would work best for Iraq.

A family that can keep its home cool for half the cost is better off even if spending falls. The [proposed study in Samawah](docs/next-national-study.md) would follow an equipment order through to the family’s bill, hours of comfort and repair costs. That would let us measure how an investment changes daily life.

## How the other parts of the project fit

This [earlier proposal](REFERENCE.md) shows one way to finance production and share its returns. [Open the full diagram](docs/diagrams/business-value-chain-overview.svg) to follow the money from investment in factories through sales, upkeep and payments to residents.

![Sources of investment, decisions about repairing or building facilities, sales to customers, and how revenue and public benefits are distributed](docs/diagrams/business-value-chain-overview.svg)

### The name and the early software

| A cylinder seal and the impression it makes | Concept art for a digital Iraqi dinar |
| --- | --- |
| ![A carved cylinder beside the scene it leaves when rolled across a surface](cylinder_seal_diagram.jpeg) | ![An illustration of a blue cylinder seal with a banknote and coin](1776870497788.png) |

The [software prototypes](DEVELOPMENT_GUIDE.md) explore payments, mobile wallets and project records. These screens use demonstration data. The Central Bank of Iraq name is part of the design and implies no official endorsement. The economic simulator runs independently of these tools.

| Signing in | Dashboard overview |
| --- | --- |
| ![Prototype sign-in page with test roles](cbi_login_screen.png) | ![Dashboard with sample counts of users, industrial projects and reports](cbi_dashboard_screen.png) |
| **Industrial projects** | **Accounts** |
| ![Example industrial projects with operating status, employment and capacity](cbi_projects_screen.png) | ![Sample accounts showing verification status, balances and credit scores](cbi_account_management.png) |

## Read further or check the work

- [Economic principles and alternatives](docs/economic-principles-and-development-plan.md) · [English brief](INSTITUTIONAL_BRIEF.md) · [الموجز المؤسسي](INSTITUTIONAL_BRIEF_AR.md)
- [Evidence and limits](STATUS.md) · [Reproduce earlier studies](archive/) · [Full documentation index](DOCUMENTATION_INDEX.md)
- [Software development guide](DEVELOPMENT_GUIDE.md) · [Report a security issue](SECURITY.md)

After building the simulator, run `python3 -B national --audit` to check the published figures against the accounting rules and file checksums.
