# What could every city share?

[Run the city programme](https://modernecotech.github.io/cylinder_seal/#city-networks) · [OpenSourceRail outlines](https://github.com/modernecotech/OpenSourceRail/blob/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) · [Computing and robotics](https://github.com/modernecotech/OpenSourceDataCentre/tree/main/data/ai-ready) · [Material recovery](https://github.com/modernecotech/EcoCollect/tree/main/national)

A family might reach a clinic without buying a car. A motor workshop could supply trains, irrigation pumps and recycling lines. Iraqi operators could run the computing behind all three. The question is what gets delivered, what families can afford, how much equipment still comes from abroad and which other services lose resources along the way.

The browser opens on the existing national simulation. Choose **Try the 139-city plan** to allocate urban track to cities, then **Test a denser timetable and more investment**. Move the year slider, choose a city or open the sections on industry and the equipment behind public services. Every run settles the country from 2027 through 2050, including households outside the urban register.

## Two decisions that change the outcome

The first expansion increases the urban track requirement, gives trains five times their original weight within the existing operating budget, tests lower computing overhead and pays for resin processing. Case 29 reaches all 139 cities by 2050. Annual household purchases fall by $1,270 per resident relative to the opening scenario, and two additional months miss the wider national provision test.

A separate comparison changes the timetable and the share of output proposed for investment after the first six years. The [80 combinations](experiments/rail_delivery.json) also vary export allocation and the foreign raw material share. These are conditional national experiments. No buyer list, engineering approval or supplier contract establishes these outcomes.

| Case | Urban offer, million place-km | Purchases per person, $ | Shared IQD per month at opening prices | Wider gaps, months | Machinery FX, $bn | Trade balance, $bn |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 4,924 | 79,629 | 2,222,368 | 130 | 541.10 | 615.39 |
| 29 | 21,265 | 78,359 | 2,195,898 | 132 | 533.33 | 616.05 |
| 39 | 21,265 | 92,131 | 2,491,631 | 132 | 699.65 | 643.60 |
| 69 | 21,265 | 78,393 | 2,196,487 | 127 | 533.49 | 615.76 |
| 79 | 21,265 | 92,192 | 2,493,173 | 124 | 699.97 | 643.73 |
| 80 | 21,265 | 89,826 | 2,439,341 | 127 | 596.96 | 740.03 |

All figures refer to 2050 except the gap count across 288 months. The shared amount includes the basic order and variable dividend. Dollars use constant 2024 prices. The trade balance includes oil and services. Each displayed case passes the basic-order and FX checks. Wider provision additionally checks housing, utilities, care and public services. None establishes physical access for every resident.

- **0** retains the 4,500 km urban target with national operating contracts and no assignment to individual cities.
- **29** is the 139-city proposal above. Both timetable and investment use the opening settings.
- **39** changes only the later investment target from 52% to 56% relative to 29.
- **69** changes only the timetable relative to 29. The higher bid for train paths allows more of the early service budget to be used. Their operating budgets and service offers are almost identical by 2050.
- **79** combines both changes. This is the second button. It supplies more personal purchasing power and earlier services than 29 but requires $166.64bn more machinery FX in 2050. The investment change accounts for most of the increase in household purchases.
- **80** repeats 79 assuming Iraqi suppliers need 6% of the award in imported raw materials instead of 12%. Advanced parts still take 5%. Machinery FX falls by $103.01bn. Household purchases fall too. This assumption applies to all five tender channels and requires evidence of local materials and prices. The recovery calculation supplies no automatic discount.

Read 0 against 29 as a package comparison. To isolate track expansion in the [32-way comparison](experiments/networks.json), compare cases 24 and 32. They hold service priority, computing overhead, material processing and local control constant. In that experiment case 32 corresponds to case 29 here. Case numbers only identify choices within a given experiment.

## How much railway does the country need?

The register covers all **139** Iraqi urban centres appearing from 2027 to 2050 in [UN DESA World Urbanization Prospects 2025, cities](https://population.un.org/wup/downloads/?tab=Cities). The source uses an urban definition with a 50,000 population threshold. 88 centres have entries in 2027. Smaller settlements and villages still count in the national accounts. They need separate feeder and regional access plans. The register does not cover every municipality under Iraqi law. The map uses 2050 geographic centres and the UN population series for context. Missing years remain unknown. These populations never get added to the national demographic path.

The 18 [OpenSourceRail outlines](https://github.com/modernecotech/OpenSourceRail/blob/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) propose 2,487.5 route-km and 2,909 trainsets including reserves. Each outline contributes its own length and line count. The other 121 centres each receive a proposed corridor. Its length equals the square root of the UN 2050 urban area multiplied by the median ratio of route length to square root of area in the 18 designs, about 7.48. The extension multiplier tests different layouts. Such a corridor needs site surveys, demand, gradients, walking routes and alternatives to establish its suitability. A small settlement could benefit more from a regional stop.

The resulting **6,846.1 km** uses the existing urban works account. The target rises by the shortfall relative to the existing national target. The standalone $45.417bn outline price is reference information with its own scope. Adding it to the national track and rolling stock contracts would duplicate costs. Under case 79 the urban construction account pays **176.08 trillion IQD locally and $25.15bn abroad** over 2027–50, $160.59bn equivalent in total. Including the separate intercity and freight track, construction FX is $44.34bn. Passenger rail operating imports add $6.34bn. These figures exclude financing costs and wider energy and road effects.

| Year in case 79 | Cities receiving a share of urban service | All proposed lines open in | Active urban km | Urban million place-km | Machinery FX per $100 of orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2027 | 0 | 0 | 0 | 0 | $100.0 |
| 2030 | 0 | 0 | 0 | 0 | $86.2 |
| 2035 | 4 | 0 | 55 | 5,220 | $30.0 |
| 2040 | 51 | 34 | 1,918 | 18,287 | $40.9 |
| 2045 | 129 | 111 | 4,398 | 19,786 | $31.0 |
| 2050 | 139 | 139 | 6,846 | 21,265 | $29.6 |

The proposed order offers one line per city before second lines. Within a round, earlier entry in the UN series has priority, then higher projected population per route-km, then the UN identifier. Entry dates guide planning order and do not prohibit early construction. A multi-line city's length is divided equally across its lines until detailed segment schedules are available. The construction ledger decides what is funded and commissioned. A partly built line offers no service. A city's share of delivered urban capacity is proportional to its open kilometres. Intercity and regional offers stay separate. They cannot establish that two particular stations connect.

The original timetable allows about 131,392 annual train-km per route-km. Summing annual train-km across all 18 outlines and dividing by total route length gives 236,520. The higher case tries this density as a common passenger timetable parameter on both networks. Frequency, clearance for freight, trainsets, staff and peaks need corridor-specific checks. Operating contracts share available funds, workers, power and water with other activities. The timetable limit carries no guarantee of actual dispatch. Case 79 delivers only the offer those contracts support.

The browser divides each urban mode’s annual place-km by its places per vehicle, then sums those train-km. For a uniform operating day it multiplies active route-km by two directions, 18 hours, 60 minutes and 365 days, then divides by annual train-km. The [Baghdad proposal](https://github.com/modernecotech/OpenSourceRail/blob/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/Baghdad/METROPOLITAN-DELIVERY.md) supplies the operating day. In 2050 case 79 funds about 81.75 million urban train-km, about 5% of the proposed timetable. That is equivalent to a 66-minute interval if spread uniformly. A route with concentrated service can be much more frequent. Check actual waiting times before using the journey test. The construction account assumes operating costs are covered. Use the service contracts to check what runs.

## How could a household benefit?

Select **Test 40% occupancy** on case 79. At 10 km per journey, 21.265bn urban place-km translate into 850.6m one-way journeys. Assume 60% replace road journeys and 25% serve facilities. The two groups may overlap. The 212.6m facility trips could include repeated journeys to the same school, clinic or public building. Actual 30-minute access requires the [independent area register](PROGRESS.md#public-transport-and-local-manufacturing).

The test charges all rail journeys $0.25 each, credits $1.25 only for the 510.4m trips shifted from roads and saves 15 minutes per shifted journey. That leaves **$425.3m** in annual household travel savings and **127.6m hours** in the model. The fare is an outline sensitivity. Other travel inputs are editable assumptions. Include walking, transfers and waiting on both sides. This comparison excludes car ownership, system subsidies and time spent on newly enabled trips. It never changes the national income accounts or the [separate vehicle import test](IMPORTS.md).

For safety, compare injury counts under the same reporting definition, geography and period. Multiply shifted trips by the road rate and subtract *all* rail trips times the rail rate, with both rates per million passenger trips. At 60% displacement the rail rate must be below 60% of the road rate for a reduction in this test. Include station approaches, crossings and other people affected by the journey. No observed rates have been supplied. Missing values stay unknown and negative results remain visible.

## Build Iraqi operating capability

- **OpenSourceDataCentre.** The [task workload model](https://github.com/modernecotech/OpenSourceDataCentre/tree/main/data/ai-ready) separates computing and cooling from mechanical drives. Every funded equipment vintage has its own life, efficiency and support requirements. Power usage effectiveness (PUE) is total facility energy divided by IT energy. The proposed 1.15 versus 1.35 needs site metering under Iraqi cooling conditions. In case 79, 2050 computing and cooling consume 1,989 GWh and 2.25 million cubic metres of cooling water. Robot drives consume a further 4,865 GWh. Shared public digital services and existing records hosts have separate accounts. A commissioned digital hub is no proof of sufficient accelerators or uptime.
- **EcoCollect.** In the [national material specification](https://github.com/modernecotech/EcoCollect/blob/2fa2c004f0667b1bd859624d4558de403b866ac8/national/technology.json), the PET and HDPE feed references give a 9,500 to 7,000 mix. Use them as relative weights. The proposal processes 3% of the mass of delivered public collection rounds. Each input tonne requires $300 of processing, 410 kWh and 2.8 cubic metres of water within the original service contract. Qualification uses the 72% and 81% material factors and a further 76% process yield. In case 79 about 10,408 tonnes qualify in 2050. Rejects and process losses stay separate. Actual composition, throughput, tests and buyers need measurement. The service only covers contracted rounds. Other municipal waste and product take-back accounts stay separate.
- **AI and robotics.** The 12 tasks span administration, accounting, law, design, teaching, research, management, manufacturing, construction, transport, farming and care. The dashboard connects 72 direct product qualifications and 15 linked visitor and freight routes to 15 industries. Inspect task reviews, local control, paid equipment, imported components and support. Designers could share drives, sensors, repair benches, open interfaces and technician training across industries. These opportunities become savings only through funded bids. The displayed applications are proposals. A task efficiency gain cannot establish jobs lost or leisure gained.

In case 79, the machinery account in 2050 includes **$359.22bn of finished imports and $340.76bn of foreign inputs** on $2,363.66bn of paid orders. The import share falls sharply from the opening year, but the dollar bill grows with production. The share even rises temporarily between 2035 and 2040. Dedicated AI and robotic equipment sit within investment procurement. Do not add their invoices to the national total again. The introductory [calibration review](../docs/iraq-calibration.md) explains the uncertainty in buyer demand and scale.

## Reproduction and evidence

Run from the planner directory with fresh output names. No database, application server or Python runtime is required.

```sh
cargo build --locked --release
target/release/cylinder-plan explore experiments/networks.json target/network-choices
target/release/cylinder-plan explore experiments/rail_delivery.json target/rail-choices
target/release/cylinder-plan explore experiments/rail_delivery.json target/frequent --case 79
```

The [Rust calculations](src/networks.rs) add annual network accounts and 3,336 city-year records in CSV and Parquet. Compare `networks`, `city_rail`, `construction`, `public_services`, `automation`, `gateway_skills`, `production` and `import_channels`. Service contracts record their own operating costs. Capital invoices, on-site energy and processing costs overlap the detailed lines and must be counted once.

To rebuild the embedded [city register](src/cities.json), use the UN’s [city population and surface file](https://population.un.org/wup/assets/Download/Cities/WUP2025-DB-DEGURBA-Cities-Population-Surface-Data.csv.gz) and a local checkout of OpenSourceRail at `a4767abae4f7a244cc1a6f888c437809e6b84c9b`. Replace the two source paths in this optional command.

```sh
node web/city-sources.mjs /path/to/cities.csv.gz /path/to/OpenSourceRail > target/check-cities.json
cmp src/cities.json target/check-cities.json
```

The script matches the 18 outline cities by UN code, keeps the source names for other centres and records the outline trainsets, stations, train-km and indicative installed cost. City outline data adapted from OpenSourceRail by Hayder Aziz and contributors are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Population, surface and centre data are from United Nations DESA, Population Division, World Urbanization Prospects 2025.
