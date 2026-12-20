# What should Iraq build now?

> **Earlier study · 2027–2051.** Compare investment decisions as energy prices, imports and engineering costs change. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

**[Save the technology explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/adaptive/index.html)** and open the file offline. Choose one of three questions, compare two plans under the same conditions, follow changes from 2027 to 2051 and save a short brief. The explorer, saved briefs and detailed decision logs are in English.

[Four-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/adaptive/output/pdf/iraq-adaptive.pdf) · [How to run a different experiment](METHODS.md) · [Product costs and research](CAPABILITIES.md) · [Energy, water and construction](ENERGY.md) · [Results by plan](named.csv) · [Verification record](receipt.json)

**The strongest case for early action in these experiments is to test how reliably real suppliers can keep equipment working.** Under ordinary trade, buying finished systems delivers more service than the broad domestic programme. During a severe import shock that ordering reverses. The cost and time required to switch components, verify quality and restore operation could change the decision. No single procurement rule wins in every future.

These are deterministic simulations with assumed technologies, starting skills and prices. The evidence supports investigating the mechanisms. It cannot establish which Iraqi firms are ready, whether a new material works locally or when commercial fusion will be available. Figures use constant model USD. FX denotes foreign currency.

## 1. Imports become prohibitive

In 2034 imported equipment prices multiply by 3.8 and parts availability falls to 8%. Chip and software access also deteriorate. In 2044 supplies recover partially. Each plan faces the same shock and spending ceiling. Costs include the extra power programme. Equipment delivery is the mean of five service fractions, averaged across 25 years. It is separate from national access to essentials.

| Procurement plan | Delivery with ordinary trade | Delivery under shock | Shock cost, $bn | Imported inputs under shock, $bn | Secure hours in 2051 under shock |
|---|---:|---:|---:|---:|---:|
| Finished imports | 96.2% | 49.7% | 15.44 | 11.56 | 34.92 |
| Add local repairs | 86.0% | 55.9% | 12.05 | 7.60 | 35.43 |
| Selective production | 90.0% | 62.6% | 13.05 | 8.04 | 36.32 |
| Broad development | 93.8% | 65.2% | 12.64 | 7.23 | 36.12 |
| Adapt to evidence | 92.9% | 64.6% | 12.79 | 7.46 | 35.96 |

The adaptive buyer begins with five available bids. By 2031 it has 27, including redesigned pumps and locally integrated computing. After the shock, 29 options in 2034 coexist with delivery of only 23% of computing demand. A bid might qualify for a small award. Existing machines still depend on scarce parts. In 2035 the planner shifts $237.5m of purchasing authority from new power projects toward equipment. In 2036 it has no feasible new orders and old equipment continues operating at reduced capacity.

[Change one assumption](controls.csv). With no spare inventory, mean adaptive delivery falls to 59.2%. With no research it falls to 57.2%. Raising the annual allocation for equipment from 500 to 750 GWh brings delivery to 81.7% and raises cumulative technology and power spending from $12.79bn to $15.51bn. That electricity competes with other uses.

## 2. AI makes engineering cheaper

In 2031 the potential speed of selected tasks rises eightfold. The assumed task mix and full computing service give an effective engineering multiplier of 4.22 that year. The adaptive plan completes 63 trials over the horizon in both ordinary and faster research conditions. Cumulative testing cost falls from $160.92m to $139.34m. Mean delivery rises from 92.85% to 94.93%, yet final secure time slips from 38.54 to 38.27 hours. A cheaper experiment does not guarantee better living conditions.

With the same AI change and weak trial performance, 23 of 40 trials fail at a cost of $48.65m. Failed routes record what went wrong and pause until conditions change. Qualification expires. Materials still require laboratory capacity, energy and working machines. With the equipment electricity allowance halved to 250 GWh, faster research yields only 49.5% mean delivery. Doubling the labour allowance alone has little effect.

## 3. Firm energy arrives abroad first

Test a **hypothetical** commercial fusion offer against solar, storage and grid reinforcement. From 2033 international competition strengthens and annual public oil receipts in the model fall from $99bn to $88.11bn. The Iraqi offer in 2044 can first deliver in 2048. With that offer ten years earlier, first delivery is in 2038. Existing installations continue operating subject to costs, remaining lives and parts.

| Adaptive industry with different power plans | Additional electricity delivered, TWh | Power and equipment spending, $bn | Water used, million m³ | Secure hours in 2051 |
|---|---:|---:|---:|---:|
| Wait for firm power | 12.0 | 9.22 | 56.2 | 37.55 |
| Compare available bids | 169.5 | 20.22 | 59.6 | 37.94 |
| Grid, solar and storage | 178.9 | 21.53 | 40.5 | 38.00 |

If the local offer never arrives, the waiting buyer delivers no additional electricity. Comparing available bids still delivers 174 TWh over 25 years. Bringing the offer forward raises cumulative power and equipment water use to about 235 million m³. International and domestic timing are separate inputs.

The oil path leaves **$31.39bn in inherited government arrears** by 2051 under all three arrival dates. The flexible plan with a late offer leaves $619m of unfinished energy work, plus $9.47bn for future replacements across the programme. In that case, lower-income adults average 3.70 secure hours a week in 2051, compared with 51.81 in the owner group. These synthetic groups highlight distributional risk. They cannot estimate Iraqi households’ actual hours.

## What could reverse the result?

The [main search](comparison.csv) crosses 240 designs with [twelve dated futures](worlds.json). The annual target for wider services stays at $7.6bn. Only four of 2,880 cases close above their own starting secure hours, all under exceptionally cheap imports. Fifty-one designs are undominated on the stated objectives. Every design encounters a financing problem in four futures. Frequencies are counts of experiments with no assigned probabilities.

The [72 follow-up cases](provision.csv) hold a higher $13.8bn spending ceiling constant for the adaptive plan. At an $11.8bn annual service target and a 750 GWh equipment allowance, secure time rises in ten futures. Seven of those also end without inherited arrears. Investment redirected averages $194.6bn over 25 years. The highest target still yields just 4.90 hours a week under intense climate stress and 9.06 under overlapping shocks. Even under ordinary conditions, the 46.39-hour national average includes only 6.08 hours for the lower-income group.

**A practical first measurement programme** could compare interchangeable pump drives with complete imports, verify repair time under a lost supplier, test shade materials after weathering and measure the full cost of keeping one computing service available offline. Use local service, ecological and household measurements before expanding. The [model boundaries](METHODS.md) explain why these are questions for fieldwork.

[All 2,880 case records](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/adaptive/results.parquet) · [Annual observations for the reader](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/adaptive/public.json) · [Editable choices](plans.json) · [Inherited national accounts](../coupled/) · [Regional evidence](../atlas/) · [Household and time assumptions](../coupled/LIVING.md)
