# What can a neighbourhood choose to do?

The [activity catalogue](activities.csv) describes **94 services and two references to work already counted**. A visit, a concert, a repair or a riverbank project can be worth doing without a sale. Every activity still needs time, tools and a way to cover its cash expenses.

Use the [same service](../engine/social/catalogue.py) with different [ownership, financing and participation choices](../engine/social/policy.py). The input describes what people would do. The scenario determines how much can be delivered and who receives the proceeds. A cooperative workshop, a municipal service and a private workshop can start with the same repair specification. An ownership change alone provides no additional workers, money or materials. An arrangement with volunteer labour still requires willing participants. The current calculator assigns these settings at programme level.

## A repair order from request to follow-up

Take `circular_repair`. Its output is one item returned to use. The assumed inputs are 0.68 paid hours, 0.15 volunteer hours, 0.36 kWh, one litre of water and 0.21 kg of materials. Its share of equipment capacity costs $3.80 with a six-year service life. Annual upkeep costs $0.40.

At $4 per paid hour and the [illustrative service prices](../engine/social/services.py), the order costs **$3.85** before changing tasks, prices or delivery rates. This includes $2.72 of wages and about $0.63 for equipment rental. Charging the full equipment cost as well would double count it. A grant can cover the bill without charging the household.

The useful question is whether the item **still works after 90 days**. Check repeat faults and interview nearby repair shops about lost orders. A larger count of repairs could mean longer product life, frequent failures or displaced work. Neither the outcome nor the harm is an observed effect of this model.

## Choose a starting mix

Each family has eight variants. A variant number selects one row across the families. The sequence generally moves from everyday provision through outreach, training, shared facilities, maintenance, joint participation, information and a special local case. The numbers are for selection. They carry no quality ranking.

| Family | First activity | Direct output unit | What to check afterwards |
|---|---|---|---|
| Care | `care_visits` | Visit hour | Did people want the visits and feel less isolated? |
| Learning | `learning_tutoring` | Learner hour | Can pupils read independently after a term? |
| Culture | `culture_music` | Audience attendance | Who returned and who experienced unwanted noise? |
| Ecology | `ecology_riverbank` | Square metre tended for a year | What survived the dry season and how much water did it use? |
| Cooling | `cooling_roof` | Square metre of roof serviced | Did indoor comfort improve after dust accumulated? |
| Food | `food_storage` | Ten kilograms stored for a week | How much fruit remained saleable? |
| Circular materials | `circular_repair` | Item returned to use | Does it still work? |
| Energy | `energy_audit` | Workshop review | Did operating interruptions decrease? |
| Mobility | `mobility_walking` | Accompanied trip | Could residents with different mobility needs join? |
| Heritage | `heritage_archive` | Record catalogued | Can a family retrieve it under the agreed permissions? |
| Digital access | `digital_access` | Assisted session | Did the visitor complete the intended task? |
| Civic activity | `civic_stewards` | Hour of shared site care | Did usable opening hours rise or paid shifts disappear? |

**A scale check.** One of each starter unit per adult over one year requires 4.08 paid hours, 2.54 voluntary hours, 1.93 kWh, 23.3 litres of water, 0.767 kg of materials, $24.63 in equipment capacity and $2.90 in upkeep per adult. At the example prices, using annual equipment rent of $4.67, the cash requirement is about **$24.33 per adult**. This is a unit check. Actual orders depend on care demand, funding, ecology allocations, voluntary time, maintenance and physical limits. Choosing the same weighting for two services need not buy the same quantity.

To try a different mix, pass a `portfolio` object using positive weights that sum to one. The [service calculation](../engine/social/services.py) treats care separately and divides the other spending between ecological work and other services. Read these as relative weights within each group.

```json
{
  "portfolio": {
    "care_visits": 0.25,
    "ecology_riverbank": 0.25,
    "circular_repair": 0.30,
    "learning_tutoring": 0.20
  }
}
```

## Keep output, time and benefit separate

- **Identification.** The `id` is stable within a comparison. The `family` and positive integer `variant` identify the slot. The `title` and `unit` together describe the delivered output.
- **People and evidence.** The `participants` deliver or help design the service. The `beneficiaries` are its intended users. The `outcome` is a hypothesis, the `adverse_effect` is a plausible harm, and `uncertainty` names a reason results might change. The `evidence` field proposes a local check. No survey, test or audit in this column is claimed to have taken place.
- **Time.** The `paid_h` and `volunteer_h` coefficients are delivery hours per output unit. A music attendance uses a share of the performers' and venue workers' time. It does not tell us how long the listener stayed. Common hour equivalents across activities describe effort. They cannot establish hours of family care freed, gains in learning, restored land area or personal wellbeing. The `automation` fraction represents the assumed share of paid tasks susceptible to automation. Actual changes depend on adoption, equipment costs and available electricity.
- **Physical requirements.** `power_kwh`, `water_l` and `material_kg` describe direct additional inputs per output. A service handling ten kilograms of food or recycling may use only a small quantity of new supplies. The handled material is outside that additional input. No avoided energy, food loss, carbon or water is automatically credited from an expected outcome.
- **Equipment and upkeep.** `capital_usd` buys capacity for one output unit per year. `life_y` is the assumed useful life in years. The service calculation spreads replacement cost across the life through an annual rental. The `upkeep` field describes the work and `maintenance_usd` gives its annual cash cost per unit of capacity. These are model dollars. The rental approximation does not demonstrate that a supplier can finance the initial purchase.
- **Boundary.** Variant 8 contains two `reference_only` rows. The [PET shade businesses](../choices/CHAIN.md) and the [Baghdad rail account](../inputs/rail.json) already contribute to the [national backdrop](../engine/social/anchors.py). Their placeholders have zero additional inputs and a one-year reporting period. Actual costs stay in the source models. Variant 8 therefore selects ten additional services. Explicit orders for either placeholder are rejected. A renamed duplicate still needs human review.

## Evidence and limitations

Every numerical row has `status=assumed`. These are hypothetical local service arrangements for Iraq in 2027–2051. No row is a measured national cost, observed take-up rate or proven impact. The `source` codes below identify contextual reading or an existing account boundary. They supply **no numerical calibration** for the service coefficients.

| Code | What informed the selection |
|---|---|
| `ilo_care` | The [ILO study of paid and unpaid care](https://www.ilo.org/publications/major-publications/care-work-and-care-jobs-future-decent-work) motivates recording unpaid time separately and asking who bears it. |
| `oecd` | The [OECD wellbeing framework](https://www.oecd.org/en/topics/measuring-well-being-and-progress.html) motivates looking at skills, social connections, access and distribution alongside economic outcomes. |
| `unesco_mosul` | [UNESCO’s work on cultural life in Mosul](https://www.unesco.org/en/revive-mosul/cultural-life) provides Iraqi examples of music, cinema, literature and creative spaces. |
| `seea` | [UN ecosystem accounting](https://seea.un.org/en/methodology/ecosystem-accounting) distinguishes ecosystem extent and condition from service flows and identifies the locations of beneficiaries. |
| `undp_energy` | [Energy transition in Iraq, page 74](https://www.undp.org/sites/g/files/zskgke326/files/2025-09/energy_transition_in_iraq_english_version_250914_122841.pdf#page=74) discusses building efficiency and shading choices. |
| `fao_dates` | [FAO’s date palm initiative in Iraq](https://www.fao.org/one-country-one-priority-product/news-and-events/news/iraq-launches-the-implementation-of-fao-s-global-ocop-initiative-for-sustainable-date-palm-development/en) connects growing, post-harvest handling and market access. |
| `iraq_environment` | [Iraq’s environmental strategy, page 53](https://www.undp.org/sites/g/files/zskgke326/files/2024-09/undp_iq_nes_english_final_26_8_2024.pdf#page=53) identifies waste recovery and recycling objectives. |
| `choices_pet` and `rail` | [PET chain](../choices/CHAIN.md) and [rail lifecycle inputs](../inputs/rail.json) identify supply already modelled elsewhere. |

## Make a local copy

Copy [activities.csv](activities.csv), retain the header and edit one activity at a time. Use `society.catalogue.load(path)` to validate a local file. It accepts subsets and extra variants. Use a unique lower-case family prefix, a unique ID, a positive lifetime and a distinct variant number within each family. The loader checks required text, finite nonnegative inputs, automation shares and the two shared references. It cannot verify evidence or establish local feasibility.

From the `national` directory, run the checks and inspect a starter service.

```sh
python3 -B -m unittest -q society.test_catalogue
python3 -B -c 'from society.catalogue import load, primary; print(load()[primary()[0]])'
```
