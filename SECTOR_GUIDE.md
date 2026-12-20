[National comparison](NATIONAL_RECORD.md) · [Investment programme](INVESTMENT_PLAN.md)

<!-- begin sector-guide -->

## Iraq’s economy on one page

**Start with a household order.** A family buys date biscuits from an Iraqi bakery. A second order gives a mill and a date processor a reason to expand. The processor orders a sorter, a Mosul workshop makes fixtures, a software company trains the inspection system and a carrier leases refrigerated crates. A foreign bakery might later buy the filling, order a machine or license the process. Each sale needs its own buyer.

| Question | What the Basket First simulation shows | Explore the plan |
| --- | --- | --- |
| What changes for my family? | Residents can afford the basic basket. In 2031 the model still shows a shortage of **3.37 million homes** and public services meet **16.5% of care needs**. | [Purchasing power and housing](#what-a-household-would-see) · [Care, learning and local services](#what-public-services-would-deliver) · [Sports, culture and leisure](#what-people-could-do-in-their-free-time) |
| What could my business supply? | **13 of 15 local supply bids** attract investment by 2050. These include pumps, garments, software and food processing. | [Factories](#what-iraqi-factories-would-make) · [Everyday products](#everyday-products-for-iraqi-buyers) · [Farms and food](#farms-food-and-rural-industries) · [Materials and reuse](#where-the-inputs-could-come-from) · [Local tenders](#which-imports-iraqi-suppliers-could-replace) |
| What does my area need before it can grow? | By 2031, **1,744 new schools** and **4,592 equipped hospital beds** open. Power and water shortages persist. | [How investment responds to shortages](#how-investment-responds-when-delivery-falls-short) · [Homes, schools and infrastructure](#homes-schools-and-infrastructure) · [Power and machines](#power-and-machinery-for-iraqi-production) · [AI and robotics](#where-ai-and-robotics-save-work) · [Visitor facilities](#how-to-serve-different-visitors) · [Regional proposals](#where-the-money-would-go) |
| What could Iraq sell abroad? | **15 goods categories** and **21 service categories** receive investment for exports by 2050. The rest remain proposals for that market. | [Manufactured goods](#manufactured-goods-for-international-buyers) · [Service businesses](#services-iraq-could-sell-abroad) · [A free city](NATIONAL_RECORD.md#a-free-city-with-its-own-airport) |
| How would Iraq pay for imported equipment? | Iraq borrows **$150bn** in 2027–31, pays **$32.81bn** in interest over the life of the loans and finishes repaying principal in **2040**. | [Investment and public spending](#what-the-plan-costs) · [Decisions by year](#what-to-check-before-expanding) · [Equipment loans](docs/transition-income.md) · [Alternative budgets](NATIONAL_RECORD.md#which-plan-improves-everyday-life) |

**How to read this guide.** From here through the review checklist, the figures come from one [Basket First simulation](docs/data/transition-terms.json) except for the labelled comparison of earlier rules. They illustrate possible purchases by households, government and firms. The product ranges, candidate locations and customer tests are proposals. Iraq has made no commitments through this study. A funded industry can support many products. The simulation prices the industry or contract, without assuming a separate factory or a guaranteed sale for each example.

### What a household would see

**What can a person rely on without a job?** The basic basket comes first. Extra orders depend on available production and the assumed appetite for new purchases. A household needs money of its own for wallet spending. In 2050 the basic basket accounts for **2.5%** of the full amount purchased. The annual figures below are per resident in constant 2024 US dollars.

| Year | Basic basket | Earlier claims | Optional orders | Wallet and savings | All purchases |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2027 | 1,928 | 0 | 0 | 1,296 | 3,225 |
| 2031 | 1,891 | 0 | 34 | 1,411 | 3,336 |
| 2035 | 1,888 | 0 | 46 | 3,515 | 5,449 |
| 2040 | 1,898 | 0 | 3,758 | 7,905 | 13,561 |
| 2050 | 1,970 | 0 | 29,112 | 49,052 | 80,135 |

[Follow household and producer balances by year](docs/data/iraq-household-sources.csv). Firms can return existing cash to residents when there is unsold Iraqi output ready for delivery. Existing orders, overdue basic payments, payroll and working loans take priority. The expected import bill must fit the foreign cash left after allowing for the next month of imports, outstanding equipment principal and overdue interest. The payment reaches households the following month and creates no new IQD. [See what determined each monthly payment](docs/data/iraq-feedback-monthly.csv).

**What moves prices?** The largest monthly rise in this run is **1.61%** in 2027-01. Production uses 100.0% of available capacity and 10.02% of funded ordinary orders go unfilled. The model records how each contributes to the next price alongside the assumed tendency for prices to move back towards their opening level. Firms make extra distributions from old cash in 153 months. In 6 months foreign commitments leave no room for an otherwise possible payment.

**[Explore 38 household scenarios offline](docs/iraq-scenarios.html)** or [compare the stress tests](docs/transition-income.md#how-much-can-households-count-on) to see how demand, savings withdrawals and producer distributions change outcomes.

Newly issued currency outstanding reaches **1,298 trillion nominal IQD** in 2050. A supplier redemption retires IQD. Releasing existing cash to families instead can raise orders, production, imports and prices. The model pools producers and does not establish individual firms’ liquidity or the inflation response of an actual currency system.

#### Purchasing power and human development

| Year | Basic IQD per month | Purchases $ per year | Paid h per adult | Care needs met | Homes missing | HDI proxy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 208,891 | 3,225 | 492.4 | 15.7% | 2,590,883 | 0.696 |
| 2031 | 204,866 | 3,336 | 148.2 | 16.5% | 3,373,427 | 0.717 |
| 2035 | 204,580 | 5,449 | 85.8 | 16.8% | 2,084,277 | 0.742 |
| 2040 | 205,648 | 13,561 | 79.3 | 17.1% | 0 | 0.804 |
| 2050 | 213,421 | 80,135 | 134.7 | 17.2% | 0 | 0.858 |

Basic credit is the average monthly payment per resident at opening retail prices. Purchases include all sources of household spending in constant 2024 US dollars per person. The model measures paid hours per adult per year, including adults with no paid work. The Human Development Index (HDI) is a conditional estimate using the programme target of 18% of estimated care need.

<details>
<summary><strong>Can each household group cover the basket without a wage?</strong></summary>

| Household group | 2027 basic IQD | 2050 basic IQD | Months observed | Basic shortfalls | Unfilled wallet months |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lower income | 207,641 | 214,299 | 288 | 0 | 36 |
| Other households | 207,641 | 212,395 | 288 | 0 | 36 |
| Higher income | 207,641 | 210,491 | 288 | 0 | 36 |
| Care or disability example | 232,641 | 233,860 | 288 | 0 | 36 |

The first two amounts are monthly averages per person at opening prices. We compare each month’s requirement with that month’s basic credit alone. The final column counts months when some ordinary purchases failed, even if the basics cleared. A group average can conceal households whose individual needs went unmet.

[Monthly statements for the four groups](docs/data/iraq-group-months.csv) · [Yearly allocations for 18 governorates](docs/data/iraq-regional-provision.csv)

The geographic split uses opening population shares. The regional file gives the payment in millions of model dollars and the service budget in dollars per resident. The blank joint access field means we lack linked records showing which residents actually received housing, care, education and other services together.

</details>

**Check access as well as income.** The monthly basket clears in this run, yet the housing shortage grows in the opening years. Meeting a funded care order also leaves much of the estimated need for care unmet. Families would need to see waiting times, travel distance, accessibility, quality and out-of-pocket costs in their own neighbourhood.

<details>
<summary><strong>How ten kinds of household demand guide factory and service investment</strong></summary>

| Household use | IQD tn | FX $bn | Of which targeted tooling $bn |
| --- | ---: | ---: | ---: |
| Food and eating at home | 2,877.41 | 267.14 | 81.01 |
| Housing services and regular repairs | 2,591.86 | 240.66 | 84.45 |
| Clothing and footwear | 585.41 | 54.35 | 22.80 |
| Appliances, furniture and home systems | 767.29 | 71.10 | 58.42 |
| Personal care, childcare and household help | 745.47 | 68.96 | 79.11 |
| Transport and travel within Iraq | 1,214.41 | 112.73 | 52.13 |
| Health and learning paid by families | 780.98 | 72.52 | 26.98 |
| Digital access and subscriptions | 581.59 | 53.92 | 38.86 |
| Culture, outings, sports and eating out | 1,348.97 | 124.50 | 201.58 |
| Other goods, finance and local services | 978.48 | 90.74 | 58.56 |

Each spending category also directs a share of qualifying household inputs to [specific suppliers](national/iraq/life/data/competition.json). Their orders compete for investment and have to fit installed capacity. Delivery experience enters later export quotes. The coefficients are assumptions about the inputs each category requires. The model cannot yet trace every individual product to a verified bill of materials.

The two currency columns cover the full period. They combine the model’s response to unfilled household orders and the portion of general domestic expansion assigned by the next year’s supply mix. The last column is the targeted portion already included in those bills. It shows where orders prompted new tooling. These figures exclude the separate supplier bids below.

</details>

### What the plan costs

![Annual capital purchases split between Iraqi work, the country’s own foreign cash and equipment loans](docs/diagrams/iraq-sector-capital.svg)

| Account | 2027–31 IQD tn | 2027–31 FX $bn | 2027–31 total $bn | 2032–50 total $bn |
| --- | ---: | ---: | ---: | ---: |
| Launch factories, supplier tooling and upgrades | 99.22 | 238.32 | 314.64 | 10,467.38 |
| Homes, public buildings, transport and sites | 167.84 | 68.41 | 197.52 | 1,249.09 |
| Grid expansion | 67.19 | 40.33 | 92.02 | 153.27 |
| Local programmes including water and farm works | 2.71 | 3.26 | 5.34 | 45.35 |
| Local suppliers and household demand | 56.24 | 20.88 | 64.14 | 11,708.37 |
| AI, robotics and task equipment | 4.84 | 3.60 | 7.32 | 141.37 |
| Production for export | 0 | 0 | 0 | 1,378.45 |
| Service exports including visitor facilities | 0 | 0 | 0 | 2,038.59 |
| Renewal of existing assets | 92.54 | 47.89 | 119.08 | 5,699.77 |
| **All capital** | 490.57 | 422.69 | 800.05 | 32,881.62 |
| Public services and payroll | 393.46 | 10.16 | 312.82 | 8,525.97 |
| Operating the grid and automation | 2.82 | 0.84 | 3.01 | 96.50 |

**Read across a row.** The first two columns split the five-year cost into local digital dinars in trillions and foreign payments in billions of US dollars. At the accounting conversion of 1,300 IQD per dollar, 1.3 trillion IQD equals $1bn. The third column combines those two amounts. The last column covers the following 19 years. These are period totals at 2024 prices. Public services and the operating bill are separate from capital. Foreign loans finance part of the import bill and are already counted in it.

**Why the later bill is so large.** The model assumes rapid gains from automation and a growing market for Iraqi exports. Those gains compound over 19 years. A planner should reprice each stage against measured output, actual electricity supply, signed orders and cash received before treating it as affordable. The zeroes for early export investment refer to dedicated export capacity. Iraqi factories already receive domestic orders in those years.

Below, **IQD tn and FX $bn cover 2027–2050 unless the table specifies another period**. The model apportions shared machinery imports across ordinary investment orders. Each line therefore carries an estimate of foreign content. A supplier quotation would replace that estimate.

[Annual invoices by project, source and currency](docs/data/iraq-sector-invoices.csv) · [Annual export bids and sales](docs/data/iraq-sector-exports.csv) · [Repayment schedule and cash risks](docs/transition-income.md) · [Replay this guide](scripts/sector_guide.py)

<details>
<summary><strong>Follow foreign cash through all 24 years, including interest and repayment, $bn</strong></summary>

| Year | Opening FX | Net exports received | Other imports | Draw | Principal | Interest | Closing FX | Debt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 40.00 | 99.82 | 137.87 | 52.70 | 0 | 0.97 | 53.68 | 52.70 |
| 2028 | 53.68 | 99.73 | 140.48 | 46.65 | 0 | 3.05 | 56.53 | 99.35 |
| 2029 | 56.53 | 99.65 | 134.94 | 28.38 | 6.59 | 4.13 | 38.89 | 121.14 |
| 2030 | 38.89 | 99.56 | 109.82 | 14.08 | 12.42 | 4.74 | 25.55 | 122.80 |
| 2031 | 25.55 | 94.87 | 85.68 | 8.19 | 15.97 | 4.88 | 22.09 | 115.03 |
| 2032 | 22.09 | 90.17 | 57.31 | 0 | 17.73 | 4.28 | 32.95 | 97.30 |
| 2033 | 32.95 | 90.92 | 48.56 | 0 | 18.75 | 3.55 | 53.00 | 78.55 |
| 2034 | 53.00 | 92.77 | 105.45 | 0 | 18.75 | 2.80 | 18.78 | 59.80 |
| 2035 | 18.78 | 101.52 | 71.15 | 0 | 18.75 | 2.05 | 28.36 | 41.05 |
| 2036 | 28.36 | 146.26 | 67.81 | 0 | 18.75 | 1.30 | 86.76 | 22.30 |
| 2037 | 86.76 | 192.83 | 78.03 | 0 | 12.16 | 0.67 | 188.73 | 10.14 |
| 2038 | 188.73 | 245.80 | 93.49 | 0 | 6.33 | 0.29 | 334.42 | 3.81 |
| 2039 | 334.42 | 309.69 | 118.26 | 0 | 2.78 | 0.10 | 522.96 | 1.02 |
| 2040 | 522.96 | 385.72 | 150.06 | 0 | 1.02 | 0.02 | 757.57 | 0 |
| 2041 | 757.57 | 475.53 | 190.22 | 0 | 0 | 0 | 1,042.89 | 0 |
| 2042 | 1,042.89 | 580.56 | 240.61 | 0 | 0 | 0 | 1,382.84 | 0 |
| 2043 | 1,382.84 | 702.23 | 299.32 | 0 | 0 | 0 | 1,785.76 | 0 |
| 2044 | 1,785.76 | 843.60 | 358.82 | 0 | 0 | 0 | 2,270.54 | 0 |
| 2045 | 2,270.54 | 1,007.99 | 426.88 | 0 | 0 | 0 | 2,851.65 | 0 |
| 2046 | 2,851.65 | 1,197.83 | 508.15 | 0 | 0 | 0 | 3,541.34 | 0 |
| 2047 | 3,541.34 | 1,418.44 | 603.91 | 0 | 0 | 0 | 4,355.87 | 0 |
| 2048 | 4,355.87 | 1,681.01 | 722.43 | 0 | 0 | 0 | 5,314.44 | 0 |
| 2049 | 5,314.44 | 1,984.07 | 861.21 | 0 | 0 | 0 | 6,437.30 | 0 |
| 2050 | 6,437.30 | 2,302.76 | 1,023.16 | 0 | 0 | 0 | 7,716.90 | 0 |

Net export receipts here include crude oil and deduct export inputs, oil costs and selling fees. Other imports cover households, equipment, public services and remaining operating costs. Opening cash plus net receipts and loan draws, less those imports, principal and interest, gives closing cash. The model keeps these balances separate from domestic IQD. Small differences reflect rounding.

</details>

### What Iraqi factories would make

The opening programme buys productive equipment for ten groups of factories and workshops. These are proposed allocations of the settled **2027–2031** orders. Toolrooms, testing facilities and maintenance teams can serve several industries. A customer pays once for the finished line even if several firms helped build it.

| Factory and candidate area | First Iraqi work | Next products and income | IQD tn | FX $bn |
| --- | --- | --- | ---: | ---: |
| **Machine tools and metrology** · Baghdad and Mosul | Machine bases and fixtures plus installation and apprenticeships | Qualify fixtures then rebuild spindles and sell inspection contracts | 7.02 | 30.60 |
| **Electrical equipment and drives** · Basra and Wasit | Enclosures and busbars plus cable trays and on-site commissioning | Localise wound motors then win maintenance orders from neighbouring markets | 5.65 | 24.65 |
| **Pumps and water treatment** · Baghdad and Maysan | Pipework and pump casings plus installation and field repairs | Supply repair kits and sell pumping as a maintained service | 4.29 | 18.70 |
| **Food processing and cold chain** · Babil and Karbala and Basra | Wash stations and conveyors plus cold rooms and traceable crates | Build Iraqi sorters then license food brands and supply restaurant networks | 4.49 | 19.55 |
| **Glass and modular buildings** · Anbar and Najaf | Furnace structures and moulds plus framing and installation | Move from insulated windows to instrument glass and building system licences | 4.87 | 21.25 |
| **Efficient cooling and appliances** · Basra and Dhi Qar | Sheet metal work and heat exchangers plus final assembly | Produce fans and motor drives for cold stores and export spare kits | 3.90 | 17.00 |
| **Rail workshops and freight systems** · Umm Qasr and Mosul | Frames and container handling fixtures plus depot fit out | Build refrigerated containers then sell maintenance and scheduling services | 4.68 | 20.40 |
| **Electronics and computing** · Baghdad and Erbil | Boards and racks plus enclosure assembly and thermal management | Qualify locally assembled machine vision systems and export software support | 5.85 | 25.50 |
| **Technical textiles and creative equipment** · Hilla and Mosul | Cutting and stitching plus patterns and furniture assembly | Supply original sports leagues and license designs to overseas retailers | 3.31 | 14.45 |
| **Scientific and accessibility equipment** · Najaf and Baghdad | Frames and ergonomic fittings plus installation and training | Offer calibration services and license instrument designs to specialist manufacturers | 4.68 | 20.40 |

<details>
<summary><strong>Who orders the first batch, what must pass inspection and which components use FX?</strong></summary>

| Package | First customer | Acceptance test | Potential imports and spares | Loan $bn |
| --- | --- | --- | --- | ---: |
| Machine tools and metrology | Pump and packing line builders | Make 100 interchangeable pump housings to a buyer drawing under independent inspection | CNC mills and grinding centres. Servo drives and coordinate measurement systems. Spindles and ball screws. | 22.21 |
| Electrical equipment and drives | Distribution companies and industrial parks | Run a batch of 50 drives through the utility qualification test and record failures | Coil winding and drive assembly lines. Power modules and insulation test rigs. Contactors and replacement boards. | 18.16 |
| Pumps and water treatment | Municipal plants and irrigation cooperatives | Compare electricity per cubic metre on 20 installed pumps against the incumbent over 90 days | Impeller machining and membrane assembly tools. Flow instruments and test stands. Seals and membrane elements. | 13.67 |
| Food processing and cold chain | Date packers and wholesale markets | Process three traced harvest lots and verify less spoilage than matched uncooled lots | Optical sorting and filling equipment. Cameras and food quality test instruments. Compressor parts and food grade seals. | 13.43 |
| Glass and modular buildings | School and housing builders | Pass independent heat gain and breakage tests on two occupied demonstration buildings | Glass finishing and panel production equipment. Optical inspection systems and process controls. Rollers and refractory consumables. | 15.70 |
| Efficient cooling and appliances | Clinics and household appliance dealers | Meter 100 units through one summer and publish energy per cooling hour and repair times | Tube bending and compressor assembly tools. Inverter modules and thermal test chambers. Bearings and service valves. | 12.13 |
| Rail workshops and freight systems | Port and inland terminal operators | Complete 100 loaded transfers and record dwell time and cargo damage against the current operation | Wheel workshop and lifting equipment. Load sensors and condition monitoring devices. Wheel bearings and hydraulic seals. | 14.64 |
| Electronics and computing | Industrial controls firms and software studios | Deliver 1000 controller boards and disclose yield and warranty returns for a full quarter | Board placement and automated inspection lines. Processors and calibration instruments. Connectors and replacement modules. | 16.60 |
| Technical textiles and creative equipment | Sports clubs and hospitality operators | Ship 5000 garments with verified sizing and obtain two paid repeat orders | Knitting and finishing machines. Digital pattern equipment and colour testing tools. Needles and drive parts. | 9.90 |
| Scientific and accessibility equipment | Teaching laboratories and accessibility services | Obtain independent calibration certificates for 25 instruments and document user acceptance | Precision machining and optical assembly equipment. Calibrated sensors and readout electronics. Optical elements and replacement actuators. | 13.56 |

The loan column is part of the factory FX column above. It covers equipment finance over the five order years. Imported machinery may include specialist controllers and spare parts. An Iraqi workshop can take on those orders as it qualifies. The first batch must pass the buyer’s test before the proposed follow-on work has a market.

</details>

#### Everyday products for Iraqi buyers

What would go into a newly occupied home, a classroom or a local shop? Start with products that buyers replace regularly or find expensive to repair. The following are **ideas for orders**. They have no separate budget in the model. Each buyer would compare a sample and a repair offer with the delivered import. The last column identifies items to price in FX if local suppliers cannot yet meet the specification.

| Buyer and order | Products to put in the first batch | Work for Iraqi firms and reason to reorder | Possible imported inputs |
| --- | --- | --- | --- |
| Families and kitchen shops | Saucepans, baking trays, kettles, food storage tins and lunch boxes | Form metal, fit replaceable handles and lids, stock standard sizes and measure returns | Food-contact sheet, heating elements and thermostats |
| New housing developments | Kitchen cabinets, shelving, fitted wardrobes, doors and window screens | Cut panels to common sizes, install by room and replace a damaged panel without replacing a unit | Certified board, hinges, runners and hardware |
| Plumbers and housing managers | Sinks, toilets, taps, cisterns, shower fittings and drain covers | Cast and finish fittings, test for leaks and offer interchangeable repair kits to landlords | Valve cartridges, seals and specialist glazes |
| Appliance shops and repairers | Refrigerators, compact freezers, washing machines, fans and evaporative coolers | Form cabinets, wind motors and assemble locally. Track power use, warranty calls and time to repair. | Compressors, bearings, sensors and electronic controls |
| Electricians and utilities | Switch plates, sockets, LED lamps, distribution boxes and meter cabinets | Mould housings, assemble and test units, supply replacement modules and record failures | Copper, LED chips, drivers and certified protection devices |
| Families, hotels and laundries | Mattresses, sheets, towels, curtains, rugs and washable covers | Cut foam and fabrics, quilt and sew standard sizes. Reorder against wash life and wear. | Fibre, dyes, foam inputs and loom parts |
| Grocers and pharmacies | Bar soap, shampoo, washing powder, dish liquid and refill packs | Blend, fill and label batches, collect containers and compare cost per wash and repeat sales | Specialist ingredients, fragrances and dispensing pumps |
| Parents, shops and care centres | Nappies, menstrual pads, tissues, toilet rolls and absorbent bed pads | Convert rolls, cut, seal and pack different sizes. Track comfort, complaints and stockouts. | Pulp, absorbent material and specialist nonwoven fabric |
| Schools and bookshops | Exercise books, folders, pencils, rulers, backpacks, desks and stackable chairs | Print, bind, stitch and assemble furniture. Refit worn desks and refill stationery kits each term. | Paper grades, graphite cores, zips and fasteners |
| Tailors, cooperatives and retailers | Everyday shirts, abayas, trousers, school uniforms, sandals and sports shoes | Grade patterns, cut and stitch locally, offer alterations and replace soles. Measure size returns. | Technical yarns, soles and sewing equipment |
| Clinics and rehabilitation centres | Privacy screens, linen, bedside cabinets, adjustable tables, walking frames and ramps | Make frames, sew covers and fit aids with users. Record accessibility, cleaning time and parts availability. | Castors, certified tubing, height adjusters and specialist grips |
| Bakeries, restaurants and corner shops | Display racks, bread trays, mixers, insulated boxes, scales and chillers | Fabricate frames and food-contact surfaces, calibrate scales and lease equipment with maintenance | Load cells, drive units and refrigeration parts |
| Farmers and irrigation cooperatives | Seedling trays, shade mesh, drip lines, filters, small pumps and grading tables | Extrude tubing, assemble pumps and adapt graders. Compare water use, rejected produce and downtime. | Resins, filtration media, precision emitters and motor controls |
| Bus depots and delivery fleets | Seats, interior panels, van shelving, bicycle racks, cargo boxes and replacement trim | Cut upholstery, bend sheet and refurbish interiors. Compare days off the road and parts lead times. | Certified fabrics, latches, bearings and specialist adhesives |
| Workshops and building contractors | Workbenches, clamps, hand carts, ladders, fastener kits, tool cabinets and drill jigs | Bend and machine parts, certify loads, stock common spares and rent tools by the day | Tool steel, cutting inserts and precision gauges |
| Libraries, clubs and creative studios | Bookcases, board games, sports nets, padded mats, portable stages and acoustic screens | Make modular furniture and equipment, print games and replace worn parts between seasons | Specialist foam, durable mesh, sound equipment and fittings |

### Manufactured goods for international buyers

**15 of 29 civilian goods categories receive dedicated export investment.** The catalogue also shows products that could serve Iraq or wait for a better offer. A domestic order for a pump, a garment or a controller gives the supplier a reference customer. Overseas sales require a separate bid.

| Market | Examples for a first order | What it could lead to | Who would have to buy again? |
| --- | --- | --- | --- |
| **Robotics & automation**<br><em>Export investment from 2050</em> | Grippers, conveyors, camera inspection cabinets and packing cells | Lease a configurable cell to small firms, then sell vision software and maintenance | Date packers compare accepted trays per hour, stoppages and repair bills |
| **Industrial machinery**<br><em>Export investment from 2049</em> | Flour sifters, mixers, filling heads, sewing tables and moulds | Build complete lines with changeover kits and paid operator training | Mills and bottlers sign off on throughput with their own ingredients |
| **Cooling, drives & power electronics**<br><em>Export investment from 2035</em> | Cold-room controllers, variable-speed drives and solar pump controls | Offer remote fault detection and compressor exchange | Cold stores compare energy per cooled crate and downtime in summer |
| **Photonics & industrial sensing**<br><em>No dedicated export investment</em> | Optical housings, inspection lights, dust monitors and sorting cameras | Sell calibration fixtures and image analysis subscriptions | Glass plants run blind defect samples against their current inspection line |
| **Branded packaged food**<br><em>Export investment from 2036</em> | Date spreads, tahini, tomato paste, dried vegetables and shelf-stable meals | Supply bakery ingredients, franchise kitchens and private-label ranges | Grocers reorder after expiry losses, shelf fees and returns |
| **Road vehicles & mobility**<br><em>No dedicated export investment</em> | Bus interiors, refrigerated truck bodies, accessible ramps and cargo trailers | Supply modular fleet conversions and maintenance contracts | Fleet buyers compare certified payload, service days and lifetime cost |
| **Health products & devices**<br><em>No dedicated export investment</em> | Clinic furniture, mobility supports, sample racks and approved consumables | Move into instrument housings and validated service contracts | Hospitals qualify suppliers, trace lots and verify applicable approvals |
| **Modular buildings & interiors**<br><em>Export investment from 2045</em> | Insulated wall panels, window systems, flat-pack rooms and fitted kitchens | License climate-responsive floor plans and supply retrofit teams | School and hotel operators check installed price, summer comfort and defects |
| **Consumer brands & appliances**<br><em>Export investment from 2046</em> | Fans, washing machines, fridges, cookers, water filters and spare seals | Develop interchangeable parts and neighbourhood appliance repair networks | Retailers track power use, returns, years of spare availability and warranty cost |
| **Engineered components**<br><em>No dedicated export investment</em> | Pump housings, shafts, seals, fittings, bearings and fasteners | Offer short production runs, replacement catalogues and dimensional inspection | Equipment makers test interchangeability across batches and suppliers |
| **Railways & rolling stock**<br><em>No dedicated export investment</em> | Seat assemblies, door modules, freight wagons and depot fixtures | Rebuild coaches and provide depot tooling and training | Rail operators require independent acceptance and measured availability |
| **Batteries & storage packs**<br><em>No dedicated export investment</em> | Battery enclosures, monitoring electronics and stationary storage cabinets | Lease backup capacity and contract for recovery of retired modules | Clinics and telecom sites compare warranted energy delivered over service life |
| **Solar cells & panels**<br><em>No dedicated export investment</em> | Mounting rails, junction boxes, laminated modules and inspection jigs | Develop field monitoring, cleaning equipment and panel refurbishment | Solar operators compare accepted output under heat and dust after warranty costs |
| **Microchips & semiconductor packaging**<br><em>No dedicated export investment</em> | Locally designed controllers, test boards and packaging services using external fabrication | License chip designs and sell specialist test fixtures | Appliance makers place a repeat order after verified yield and landed cost |
| **Printed circuits & electronic assemblies**<br><em>No dedicated export investment</em> | Control boards, smart-meter modules, cable assemblies and sensor interfaces | Move into embedded design and test automation | Utility suppliers track field failures, certification and component lead times |
| **Clothing & footwear**<br><em>Export investment from 2034</em> | School uniforms, sports kits, everyday footwear, tailored garments and bags | Sell patterns, team merchandise and branded collections | Schools and retailers reorder after fit checks, alterations and returns |
| **Textiles & technical fabrics**<br><em>No dedicated export investment</em> | Upholstery, hotel linen, awnings, filtration cloth and acoustic felt | Supply washable performance fabrics and custom architectural textiles | Hotels and contractors check wash cycles, fading and replacement intervals |
| **Shipbuilding & marine equipment**<br><em>No dedicated export investment</em> | Workboat interiors, passenger berths, pontoons and refrigerated holds | Supply modular river transport and port workshops | Ferry and port operators verify certification, uptime and maintenance support |
| **Civil aviation manufacturing**<br><em>No dedicated export investment</em> | Certified cabin fittings, baggage carts, airport furniture and ground equipment | Supply qualified cabin modules and inspection tooling | Airports and licensed firms require supplier approval and traceable components |
| **Packaging & reusable containers**<br><em>Export investment from 2048</em> | Bottles, caps, glass jars, fruit crates, cartons, labels and insulated boxes | Operate returnable crate pools with washing, tracking and reverse logistics | Packers measure breakage, turnaround and cost per completed journey |
| **Beauty, fragrances & personal care**<br><em>Export investment from 2038</em> | Soap, shampoo, refill dispensers, fragrances and grooming kits | Offer hotel refills, branded retail collections and contract filling | Hotel buyers verify batch traceability, price per use and repeat demand |
| **Jewellery, craft & luxury products**<br><em>Export investment from 2036</em> | Contemporary ceramics, woven accessories, engraved tableware and jewellery | License patterns and run international design collaborations | Museum shops verify provenance, maker payments and sales after commissions |
| **Rebuilt industrial products**<br><em>Export investment from 2038</em> | Reconditioned pumps, motors, compressors, gearboxes and workshop machines | Exchange standard units and sell warranties and diagnostic services | Utilities compare tested efficiency, remaining life and turnaround with new imports |
| **Environmental technology**<br><em>Export investment from 2050</em> | Water reuse skids, leak sensors, sorting equipment and air monitors | Offer remote monitoring, maintenance and performance reporting | Municipalities verify water or materials recovered and full operating cost |
| **Agricultural technology**<br><em>Export investment from 2049</em> | Drip fittings, greenhouse controls, orchard sensors, threshers and grain dryers | Sell crop monitoring, cooperative equipment hire and field service | Growers compare saleable output per cubic metre, including rejected crops |
| **Scientific & laboratory instruments**<br><em>No dedicated export investment</em> | Optical benches, sampling equipment, environmental loggers and laboratory furniture | Add calibration services, data platforms and teaching kits | Universities reproduce measurements against independent reference equipment |
| **Assistive technology**<br><em>Export investment from 2046</em> | Adjustable desks, accessible controls, seating, walking aids and communication devices | Offer individual fitting, inclusive software and local replacement parts | Users and providers assess comfort, reliability, repair access and continued use |
| **Toys, musical instruments & sports goods**<br><em>Export investment from 2037</em> | Board games, play kits, ouds, percussion instruments, racquets and league equipment | Create school editions, coaching kits and downloadable music libraries | Schools and clubs verify safe use, replacement cost and repeat participation |
| **Specialty finished chemical products**<br><em>No dedicated export investment</em> | Detergents, paints, tile adhesives, sealants, coatings and cleaning concentrates | Create refill networks, specialist finishes and application services | Builders and laundries test performance, compliant handling and cost per use |

<details>
<summary><strong>All 29 goods markets by location, first investment, IQD, FX, sales and bid outcome</strong></summary>

| Export line | Candidate area | First spend | IQD tn | FX $bn | 2050 sales $bn | 2050 net FX $bn | 2050 bid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Robotics & automation | Baghdad and Mosul | 2050 | 60.22 | 5.48 | 0 | 0 | Funded |
| Industrial machinery | Basra, Wasit and Maysan | 2049 | 128.53 | 11.70 | 15.99 | 13.32 | Funded |
| Cooling, drives & power electronics | Basra, Wasit and Maysan | 2035 | 248.14 | 22.81 | 107.24 | 91.38 | Funded |
| Photonics & industrial sensing | Baghdad and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Branded packaged food | Basra, Babil and Najaf | 2036 | 120.83 | 11.05 | 76.42 | 65.22 | No capacity gap |
| Road vehicles & mobility | Umm Qasr and Mosul | — | 0 | 0 | 0 | 0 | Above rival |
| Health products & devices | Baghdad and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Modular buildings & interiors | Anbar and Najaf | 2045 | 309.97 | 28.20 | 144.35 | 125.44 | Funded |
| Consumer brands & appliances | Basra, Wasit and Maysan | 2046 | 261.94 | 23.84 | 133.97 | 114.39 | Funded |
| Engineered components | Basra, Wasit and Maysan | — | 0 | 0 | 0 | 0 | Outranked |
| Railways & rolling stock | Umm Qasr and Mosul | — | 0 | 0 | 0 | 0 | Above rival |
| Batteries & storage packs | Baghdad and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Solar cells & panels | Wasit and Hilla | — | 0 | 0 | 0 | 0 | Above rival |
| Microchips & semiconductor packaging | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Above rival |
| Printed circuits & electronic assemblies | Baghdad and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Clothing & footwear | Mosul, Erbil and Hilla | 2034 | 98.63 | 9.57 | 64.86 | 55.99 | Funded |
| Textiles & technical fabrics | Wasit and Hilla | — | 0 | 0 | 0 | 0 | Above rival |
| Shipbuilding & marine equipment | Umm Qasr and Mosul | — | 0 | 0 | 0 | 0 | Above rival |
| Civil aviation manufacturing | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Above rival |
| Packaging & reusable containers | Basra, Babil and Najaf | 2048 | 50.27 | 4.58 | 17.34 | 14.82 | Funded |
| Beauty, fragrances & personal care | Basra, Babil and Najaf | 2038 | 54.48 | 4.98 | 37.71 | 33.35 | Funded |
| Jewellery, craft & luxury products | Mosul, Erbil and Hilla | 2036 | 22.06 | 2.01 | 10.82 | 8.98 | Funded |
| Rebuilt industrial products | Basra, Wasit and Maysan | 2038 | 92.91 | 8.48 | 53.89 | 46.97 | Funded |
| Environmental technology | Basra, Wasit and Maysan | 2050 | 21.79 | 1.98 | 0 | 0 | Funded |
| Agricultural technology | Basra, Babil and Najaf | 2049 | 37.86 | 3.45 | 9.43 | 7.83 | Funded |
| Scientific & laboratory instruments | Baghdad and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Assistive technology | Baghdad and Mosul | 2046 | 44.75 | 4.07 | 21.20 | 18.13 | Funded |
| Toys, musical instruments & sports goods | Mosul, Erbil and Hilla | 2037 | 48.92 | 4.48 | 31.06 | 27.53 | Funded |
| Specialty finished chemical products | Anbar and Najaf | — | 0 | 0 | 0 | 0 | Outranked |

First spend is the first capital invoice for export capacity. A dash means none. Net FX deducts imported production inputs and selling costs before capital and debt service. The final column describes only the 2050 investment decision. An existing plant can keep selling without a new order. Outranked means other bids took priority. Above rival means the delivered cost exceeded the competing quote. Inactive lines have no qualifying quote.

</details>

### Farms, food and rural industries

**Choose the crop and the buyer together.** For each district, measure water availability, water quality, soil condition, saleable yield and the journey to the buyer. Offer farmers shared cold rooms, packing equipment, testing and transport before asking them to carry the cost of another harvest. These product ideas draw on the resource inventory. They do not assume Iraq can grow every crop competitively in every district.

| Starting point | First customers and products | Shared equipment and next business | Test before expanding |
| --- | --- | --- | --- |
| Dates and palm by-products | Bakers buy paste and syrup. Shops sell packed fruit, filled dates and gift boxes. | Graders, cold rooms and moulds support confectionery, packing machinery and dessert franchises. Evaluate fibre for boards. | Compare paid value per harvested tonne after rejects, cooling and seasonal storage. |
| Wheat, barley and pulses | Mills and kitchens order flour, bulgur, lentils, chickpea flour and prepared meals. | Shared dryers and silos support mill maintenance, bakery equipment and branded pantry foods. | Measure storage loss, delivery cost, grain quality and output per unit of water. |
| Rice and maize | Grocers test local rice varieties. Feed suppliers bid for maize. | Offer shared milling, drying and traceable grain lots. Assess husk recovery. | Compare water and delivered cost with imports before committing more land. |
| Tomatoes, peppers, onions and greens | Markets and restaurants buy fresh produce, purées, sauces and frozen vegetables. | Greenhouse fittings, irrigation valves and reusable crates support produce logistics and equipment service. | Count saleable kilograms, cooling losses and water per crate across seasons. |
| Grapes, citrus, pomegranates and other fruit | Shops and hotels buy juice, dried fruit, preserves and bakery fillings. | Shared presses, sorting cameras and bottling support flavour suppliers and chain cafés. | Verify repeat volumes outside the harvest peak and sale prices after spoilage. |
| Olives, sesame, herbs and honey | Restaurants and grocers buy oils, tahini, spice blends, infusions and honey. | Develop small-batch presses, certified ingredient supply and regional food brands. | Test purity, origin, consistency and paid reorders by batch. |
| Milk, meat, poultry and eggs | Dairies, food halls and caterers buy chilled milk, yoghurt, cheese, eggs and prepared foods. | Shared collection and refrigeration support equipment repair, packaging and distribution. | Verify inspection, traceability, temperature records and margins after feed and energy. |
| Fish and aquaculture | Local kitchens and retailers buy iced, portioned and frozen fish. | Ice plants and insulated containers serve river transport and restaurant suppliers. | Check water demand, habitat impact, stock health and waste disposal before scaling. |
| Wool, hides, cotton and other fibres | Tailors and furniture workshops buy yarn, felt, upholstery, leather goods and woven panels. | Build a design library, sample rooms, cutting tools and repair businesses. | Check usable fibre yield, wastewater, quality and the maker’s share of final sales. |
| Prunings, straw, reeds and food residues | Nurseries and makers trial soil amendments, trays, mats and acoustic panels. | Collection routes can support material testing and specialist building products. | Reserve material needed for soil and habitat first. Price collection and processing against alternatives. |

### Where the inputs could come from

| Industrial chain | What Iraqi suppliers could deliver | Critical dependency to verify |
| --- | --- | --- |
| Silica, gypsum, clays and stone | Containers, windows, glazing, ceramics, tiles, plasterboard, sanitary ware and precast building systems | Independent grade and yield measurements, furnace energy, transport distance and waste management |
| Steel and recovered metals | Sections, sheets, cable trays, cabinets, pipe fittings, fixtures, shelving and replacement parts | Separate scrap grades and certify each application. Import grades and specialist components that local mills cannot supply. |
| Natural gas, energy and industrial heat | Reliable process power, industrial steam, cold storage, glass production and heat recovery | Compare delivered power and heat cost, outages, emissions, connection capacity and alternative uses of gas. |
| Polymers, glass, paper and recovered packaging | Food containers, pipes, insulation, pallets, cartons, refill bottles and recycling services | Test material suitability, contact requirements, return rates and the cost of sorting and cleaning. |
| Fertilisers and agricultural inputs | Crop-specific inputs, soil analysis, irrigation equipment and farm advisory services | Test soil response and water quality. Purchase missing nutrients abroad when the local option is unproven. |
| Electronics, precision parts and advanced materials | Enclosures, boards, controls, instrument assembly, software, repairs and calibration | Keep a foreign supply plan for specialist chips, cells, sensors and certified parts until an Iraqi substitute qualifies. |

The [75-entry resource inventory](national/iraq/life/data/Iraq_Resource_Atlas.csv) includes imported inputs and geological leads as well as production and recovery opportunities. A listing establishes neither a recoverable reserve nor a commercial output. The inventory earns no raw-export proceeds. Open any group for the specific input, possible local use and evidence still needed.

<details>
<summary><strong>Mapped mineral · EITI 22 · 11 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Phosphate rock | Anbar | Qualify phosphate fertilisers for local farms | Crop-specific nutrient supply and staple food security | Delivered nutrient cost, contaminants and farm response |
| Bentonite clay | Anbar | Grade and form industrial sealing products | Landfill liners and canal rehabilitation | Permeability, swelling and lifetime liability |
| Sodium sulphate | Salahuddin | Evaluate local household formulation and glass demand | Cleaning products and glazing | Purity, rival delivered cost and household repeat purchase |
| Flint clay | Anbar | Form specialised refractory shapes | Maintain glass, ceramics and cement plants | Thermal cycling and replacement intervals |
| Red kaolin | Anbar | Colour-controlled architectural ceramic production | Facades and pedestrian paving | Colour consistency and installed durability |
| Porcellanite | Anbar | Qualify lightweight composite elements | Lightweight partitions and roof systems | Mass, thermal performance and weathering |
| Rock salt | Samawah, Muthanna | Separate qualified food and ordinary industrial grades | Food processing, glass and cleaning industries | Impurity and food certification by specific use |
| White kaolin | Anbar | Develop technical and household ceramics | Sanitary ware, kitchen goods and insulation | Whiteness, absorption, strength and returns |
| Native sulphur | Mosul area | Compare licensed domestic industrial supply with recovered sulphur | Local fertiliser and material industries | Remediation, air quality and lifecycle cost |
| Silica sands | Najaf and Anbar | Qualify glass feed and separate higher-purity candidates | Glazing, containers, solar covers and electronics research | Optical grade and impurity testing for each use |
| Chloride minerals | Salahuddin | Characterise salts before choosing any downstream route | Qualified commercial cleaning and service inputs | Mineral identity and waste management. No potash supply assumed |

</details>

<details>
<summary><strong>Mapped quarry material · EITI 23 · 7 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Dolomite | Anbar and Muthanna | Test glass and ceramic formulations | Construction and appliance glass | Consistent chemistry and energy per accepted pane |
| Limestone | Najaf, Karbala, Muthanna and Anbar | Build components from qualified stone and cement | Homes, stations, hospitals and bridges | Installed cost and carbon per useful year |
| Gravel | Central and southern areas | Grade aggregates for precast production | Local streets, foundations and rail | Legal sourcing, river protection and haul radius |
| Brick and cement clays | Central and southern areas | Make efficient blocks, tiles and facades | Housing and public buildings | Energy, salinity and long-term performance |
| Construction sands | Karbala, Najaf and Diwaniya | Qualify dry construction systems and precast inputs | Housing and factory floors | Grading, transport and extraction impacts |
| Gypsum | Multiple governorates | Produce board, shaped interiors and acoustic panels | Schools, clinics and housing | Moisture, acoustic and service performance |
| Feldspar sands | Najaf | Qualify mineral fraction for glazes and ceramics | Domestic flooring, tiles and glass | Recoverable grade, colour and yield |

</details>

<details>
<summary><strong>Recorded industry · USGS · 6 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Natural and associated gas | Oil and gas regions | Capture for energy, industrial feedstocks and domestic nitrogen fertilisers | Replace fuel and farm input imports | Capture cost, leaks, displacement and farm outcomes |
| Ammonia and urea industry | Existing national industry | Qualify agricultural supply for local crop needs | Farms and food production | On-farm cost and nutrient losses |
| Crude petroleum | Producing regions | Compare domestic refining and durable materials with leaving resources in place | Transport during transition, industrial feed and roads | Opportunity cost, carbon and demand under declining oil |
| Steel | Industrial sites | Form, machine and qualify structural and precision assemblies | Railways, hospitals and industrial machinery | Input origin, alloy quality and independent fatigue tests |
| Cement | Existing industry | Industrialise construction with reusable modular moulds | Public works, homes and transport | Whole building cost including upkeep |
| Recovered sulphur | Energy processing sites | Compare secondary supply with mining | Domestic industrial and crop supply | Confirm recovered grade and avoid counting native sulphur twice |

</details>

<details>
<summary><strong>Geological indication only · 10 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Iron minerals and ironstone | Northern prospects | Test economics against recovered domestic steel | Fabrication and machine parts | Ore quality, scale and competing scrap price |
| Copper mineralisation | Northern prospects | Assess against recycled and imported conductor supply | Drives, wiring, cooling and power electronics | Electrical grade and commercially recoverable supply |
| Zinc minerals | Northern prospects | Evaluate protected metal products | Transport structures and corrosion-resistant buildings | Recovery, effluent controls and coating lifetime |
| Lead minerals | Northern prospects | Prefer certified closed-loop recovery for approved products | Existing storage replacement and safe disposal | Toxicity and end-of-life liability can exclude the route |
| Chromium minerals | Northern prospects | Compare specialist alloy procurement routes | Long-lasting machinery and fixtures | Independent resource and alloy qualification |
| Nickel and cobalt indications | Northern prospects | Screen new supply alongside imports and battery recovery | Storage equipment and durable alloys | Trace occurrence gives no bankable supply |
| Manganese occurrences | Northern prospects | Screen specialty steel applications | Industrial wear components | Resource scale and market qualification |
| Barium mineralisation | Northern prospects | Grade specialist mineral products | Industrial and construction uses | Material safety and performance testing |
| Bauxite indications | Northern prospects | Compare prospects with recovered aluminium and imported inputs | Light enclosures, window frames and transit equipment | Metallurgy, power, residue and capital |
| Decorative stone and marble | Northern prospects | Precision cut and finish material in Iraq | Restoration, civic spaces and interiors | Waste recovery and pattern consistency |

</details>

<details>
<summary><strong>Agriculture · local audit · 15 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Wheat and barley | Farm catchments | Mill and blend to consistent food specifications | Bread, staples and feed where appropriate | Keep domestic food affordable before export |
| Rice and maize | Licensed farm supply | Grade for prepared meals, snacks and household foods | Staples and processed foods | Water requirement and domestic availability |
| Lentils, chickpeas and other pulses | Farm supply audit | Grade and pack ready meals and spreads | School and household nutrition | Seasonal supply, nutrition and losses |
| Dates | Palm-growing areas | Design branded confectionery, fillings and packaged snacks | Home, school and hospitality food | Farm income, water and repeat retail sales |
| Grapes, pomegranates, citrus and other fruit | Orchard regions | Cold-chain handling, preserves and finished beverages | Public catering and retailers | Harvest calendar, spoilage and quality |
| Tomatoes, peppers, onions and other vegetables | Horticulture areas | Process sorted produce into sauces and prepared meals | Local shops and restaurants | Supply continuity and seasonal processing |
| Olives, sesame and oilseeds | Farm supply audit | Finish oils, spreads and food brands | Household kitchens | Provenance, margins and import dependence |
| Herbs and aromatic crops | Farm supply audit | Qualify culinary and personal care ingredients | Food and toiletries | Product consistency and certification |
| Cotton and plant fibres | Farm supply audit | Blend with recovered fibre in domestic mills | Clothing, uniforms and interiors | Irrigation cost and fibre grade |
| Sheep, goats, cattle and buffalo | Livestock regions | Develop traceable chilled and prepared food lines | Domestic protein and hospitality | Animal welfare, veterinary status and refrigerated distribution |
| Milk | Dairy catchments | Create consistent dairy and dessert brands | Schools and family nutrition | Quality assurance and shelf life |
| Eggs and poultry | Licensed farms | Integrate domestic food-service and prepared meals | Households and local restaurants | Feed origin, refrigerated handling and retail demand |
| Fish and aquaculture | Freshwater, coastal and farm systems | Develop certified prepared foods within ecological limits | Local nutrition and hospitality | Stock assessment and habitat conditions |
| Wool, hair and hides | Livestock by-products | Finish fabrics, footwear and interiors locally | Homes and hospitality | Effluent, traceability and design rights |
| Honey and beeswax | Apiary audit | Qualify regional brands and personal care products | Food and toiletries | Authenticity and ecosystem capacity |

</details>

<details>
<summary><strong>Recovery · measure stream · 16 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Palm fronds, fibre and date pits | Date industry residues | Test fibre products and interior boards | Furniture, crates and insulation | Retain soil nutrients and verify durability |
| Straw, husks and orchard prunings | Farm and mill residues | Assess packaging, panels and local soil uses | Farm and building supply | Preserve field cover and test fire performance |
| Reeds and wetland plant materials | Community-controlled supply only | Prioritise conservation and artisan design | Heritage repairs, shade and crafts | Steward consent and ecological limits may require no harvest |
| Food residues and organics | Municipal and commercial sources | Route compliant recovery products to land and landscaping | Parks and farms | Contamination, collection cost and nutrient monitoring |
| Wood, pallets, paper and cardboard | Recovery network | Repair pallets and manufacture boxes, books and furniture | Distribution, schools and homes | Fibre quality, provenance and collection yield |
| Glass and ceramic offcuts | Construction and household collection | Reintroduce qualified cullet or ceramic inputs | Glazing, containers and tiles | Grade separation and contamination |
| Rigid and flexible plastics | Separated household and industrial streams | Sort by polymer and mould durable goods | Bins, crates, drainage and appliances | Safety approval for intended use and recycled quality |
| Steel scrap and end-of-life machinery | National recovery network | Remanufacture parts before melting | Factories and fleet maintenance | Source tracking and component reliability |
| Aluminium, copper and other non-ferrous scrap | National recovery network | Separate alloys and form components | Cooling, conductors, transport and packaging | Purity, testing and collection economics |
| Rubble and demolition material | Redevelopment sites | Recover fixtures and qualify secondary aggregates | Public works and non-structural components | Legacy contamination and independent testing |
| Tyres and rubber | Domestic fleet returns | Evaluate compliant service-life extension and surfaces | Maintenance and recreation | Wear particles and environmental performance |
| Discarded electronics | Authorised recovery operators | Prioritise repair, refurbishing and materials recovery | School and household equipment | Data erasure, warranties and hazardous residual management |
| Batteries and retired solar modules | Producer take-back network | Certified inspection, reuse or materials recovery | Stationary storage and solar upkeep | Measured remaining life, safety and disposal cost |
| Textile offcuts and used clothing | Garment and municipal sources | Repair, redesign, spin or create felt products | Schools, interiors and workwear | Blend sorting and export quality |
| Used oils and industrial residues | Licensed industrial sources | Screen lawful recovery before disposal | Plant maintenance and utilities | Chemical assay and lifecycle liability |
| Waste heat and treated water | Industrial, data and municipal sites | Substitute suitable utility demands locally | District services, industry and landscaping | Public health, salinity, seasonal mismatch and return flows |

</details>

<details>
<summary><strong>Processing or import option · 10 entries</strong></summary>

| Input | Where to check | Processing idea | Domestic use | Evidence needed |
| --- | --- | --- | --- | --- |
| Silicon metal and high-purity silicon | Feedstock qualification required | Independently compare qualified quartz, purchased silicon, wafers and cells | Power electronics, sensors, computing and energy | No assumption that silica sand meets electronic or solar feed grades |
| Photovoltaic glass, cells and modules | Qualified local and imported inputs | Assemble, qualify and warrant complete systems | Roof, farm and industrial systems | Independent yield, degradation, warranty and shipping model |
| Wafers, chips and printed circuit assemblies | Import advanced inputs until qualified | Own design, circuit assembly, packaging, test and software | Factories, appliances, rail, hospitals and communications | Compare local fabrication with foundry purchases at proved volume |
| Silicones, sealants and specialty glass | Qualify local or imported precursors | Produce high-value finished seals, glazing and optical assemblies | Building envelopes, care equipment and electronics | Separate silicone polymers from elemental silicon and silica |
| Phosphorus for storage materials | Independent qualification required | Evaluate battery-grade inputs alongside purchased cells and domestic pack assembly | Utility, household and transport storage | No battery-grade phosphate or local lithium supply presumed |
| Potassium and other crop nutrients | Imports or proven recovery | Balance purchased inputs with evidenced farm demand | Crop-specific fertilisers for domestic farms | No domestic potassium source or universal blend assumed |
| Petrochemical polymers, resins and synthetic fibres | Refinery and industrial procurement | Develop durable housings, pipes, fabrics and engineered components | Construction, hospitals and manufacturing | Recovered alternatives, emissions and end-of-life cost |
| Bitumen and road materials | Refinery and recovery streams | Qualify long-life surfaces and roofing systems | Domestic maintenance and construction | Heat ageing, whole-life cost and recycling |
| Solar, wind and hydropower services | Measured site opportunities | Provide local energy and flexible industrial supply | Factories, households, transport and cooling | Hourly availability, competing land uses and ecosystem effects |
| Brines, dissolved salts and process water | Site-specific analysis required | Evaluate co-products only against ordinary supply and disposal | Local industrial uses subject to approval | No assumed lithium, magnesium or other revenue without analysis |

</details>

### Which imports Iraqi suppliers could replace

| Iraqi supply bid | First spend | IQD tn | FX $bn | Orders filled $bn | FX saved on orders $bn | Selection |
| --- | --- | --- | --- | --- | --- | --- |
| **Cooling and appliance repair** · Basra | 2028 | 42.09 | 5.40 | 182.73 | 151.67 | Paid above parity |
| **Pumps and irrigation controls** · Maysan | 2029 | 178.86 | 20.65 | 831.68 | 690.29 | At parity or cheaper |
| **Dates and cold storage** · Basra and Najaf | 2030 | 1.33 | 0.43 | 18.38 | 15.25 | At parity or cheaper |
| **Business software and support** · Baghdad | 2030 | 30.55 | 3.40 | 108.98 | 90.45 | Paid above parity |
| **Learning media in local languages** · Baghdad and Erbil | 2030 | 15.65 | 1.78 | 56.90 | 47.23 | Paid above parity |
| **Insulating glass and interiors** · Anbar and Najaf | 2030 | 24.82 | 3.09 | 115.64 | 95.98 | Paid above parity |
| **Locally designed garments** · Mosul and Hilla | 2031 | 16.37 | 1.72 | 56.07 | 46.54 | Paid above parity |
| **Food sorting and packing lines** · Babil | 2030 | 165.28 | 18.25 | 666.03 | 552.80 | Paid above parity |
| **Protected vegetables** · Basra and Babil | 2031 | 1.02 | 0.25 | 12.04 | 9.99 | Paid above parity |
| **Electrical drives and cooling** · Wasit | 2031 | 381.19 | 38.81 | 1,369.95 | 1,137.06 | Paid above parity |
| **Precision machine tools** · Baghdad and Mosul | 2031 | 177.26 | 17.47 | 581.18 | 482.38 | Paid above parity |
| **Pulses and flour** · Nineveh | 2032 | 0.73 | 0.13 | 6.20 | 5.14 | Paid above parity |
| **Panel assembly and inverters** · Wasit | 2032 | 132.10 | 12.90 | 415.31 | 344.71 | Paid above parity |
| **Irrigated rice** · Najaf | — | 0 | 0 | 0 | 0 | Above allowance |
| **Advanced processor fabrication** · Baghdad | — | 0 | 0 | 0 | 0 | Above allowance |

The [input requirements](national/iraq/life/data/competition.json) map ten household uses to fifteen supplier bids. A larger clothing order can call for more garments, cutting tools and drives. Each order splits the existing household and equipment invoices among suppliers. Named lines compete for water, installed capacity and next year’s tooling. The previous year’s fulfilled local orders enter the cost comparison for the corresponding export product. The weights are illustrative spending shares. Verified material grades, yields and local production costs still require buyer and supplier records.

The domestic test permits a qualified offer up to 20% above the rival’s modelled cost. Water availability, demand and remaining investment funds still affect selection. **Orders filled** measure delivered supply. **FX saved on orders** deducts imported materials and parts from the value of those orders. The cost of building the new capacity is shown separately. A dash means no investment in this run. A rejected offer can return with a better design or lower cost.

### Homes, schools and infrastructure

| Asset | Unit | First ready | Ready by 2031 | Ready by 2050 | IQD tn | FX $bn |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| New serviced homes | homes | 2030 | 70,937 | 10,775,870 | 485.18 | 58.96 |
| Deep upgrades to occupied homes | upgrades | 2029 | 89,871 | 4,500,000 | 66.34 | 10.30 |
| Single-shift schools | 900-place schools | 2029 | 1,744 | 20,000 | 104.37 | 24.07 |
| Higher education and technical institutes | campuses | 2030 | 14 | 520 | 37.49 | 9.99 |
| Resident hospital capacity | equipped beds | 2030 | 4,592 | 175,000 | 46.01 | 12.26 |
| Neighbourhood care and primary clinics | centres | 2029 | 916 | 10,500 | 21.01 | 4.84 |
| Nursery and accessible day centres | centres | 2029 | 320 | 16,000 | 18.34 | 2.83 |
| Intercity and freight rail | route km | 2031 | 40 | 14,000 | 127.06 | 17.14 |
| Urban rapid transit | route km | 2031 | 13 | 4,500 | 120.75 | 16.29 |
| Complete streets and safe local routes | km | 2029 | 1,972 | 72,000 | 72.02 | 9.70 |
| Factory, workshop and logistics space | m² | 2029 | 7,941,144 | 290,000,000 | 120.50 | 16.23 |
| Serviced high streets, studios and offices | m² | 2030 | 995,816 | 135,000,000 | 93.18 | 14.27 |
| Serviced public space and shade | hectares | 2030 | 738 | 100,000 | 39.44 | 6.04 |
| Ecological recovery and habitat corridors | hectares | 2031 | 388 | 1,250,000 | 15.39 | 2.34 |
| District sanitation, utilities and reuse | district equivalents | 2030 | 19 | 2,400 | 95.36 | 12.89 |
| Local produce halls and cold chains | networks | 2029 | 88 | 3,200 | 23.39 | 3.15 |
| Local digital access and shared computing | hubs | 2028 | 183 | 3,500 | 12.23 | 1.65 |
| Repairs restoring inadequate homes | restored homes | 2029 | 352,125 | 1,350,000 | 19.32 | 5.15 |

Ready quantities count cumulative completions through each date. The two currency columns cover orders placed through 2050, including assets still being built at the end. A building can open before the service inside has enough staff, supplies or operating funds. Record the opening inspection and the first day of service separately.

| System | What to contract together | How residents would judge delivery |
| --- | --- | --- |
| Homes and neighbourhoods | Serviced plots, utility connections, accessible units, kitchens, insulation, shaded paths, repair teams and transit access | Occupied, adequate homes, monthly bills, travel time and unresolved repairs |
| Education and health | Classrooms, technical workshops, labs, school transport, equipped clinics, diagnostic facilities and referral links | School shifts, attendance, successful referrals and waiting time close to home |
| Power and cooling | Generation, substations, network upgrades, storage, roof insulation, efficient motors and maintenance crews | Peak outages, summer room temperatures, repair times and lost factory hours |
| Water and sanitation | Leak surveys, pipe renewal, metering, treatment, reuse networks and funded coastal discharge monitoring | Hours of reliable supply, water quality, reuse volumes, energy costs and service interruptions |
| Freight and travel | Port terminals, rail sidings, inland depots, refrigerated logistics, buses, safe crossings and accessible stations | Travel time, freight damage, waiting time, transfer reliability and cost per delivered tonne |
| Digital and industrial sites | Fibre, backup power, shared computing, machine shops, testing labs, serviced factory space and waste collection | Affordable access, uptime, turnaround for a prototype and the number of smaller firms actually served |

<details>
<summary><strong>Local works, maintenance, farm programmes and skills by first invoice</strong></summary>

| Local programme | Customer, inputs and skills | First spend | IQD tn | FX $bn |
| --- | --- | --- | ---: | ---: |
| Leak repair and reuse | Buyer group · municipalities. Required inputs · pipes seals and pumps. Skills · water technician. | 2028 | 22.30 | 7.71 |
| Coastal desalination | Buyer group · utilities. Required inputs · pumps membranes disposal. Skills · plant technicians. | 2028 | 0.84 | 1.19 |
| Drip scheduling and grain storage | Buyer group · farms and millers. Required inputs · meters seals bins. Skills · agronomist. | 2028 | 1.08 | 0.58 |
| Insulated reflective roof | Buyer group · homes and schools. Required inputs · graded mineral binder insulation. Skills · installer. | 2028 | 0.72 | 0.37 |
| Refurbished pumps and motors | Buyer group · utilities. Required inputs · bearings and controls. Skills · mechanic. | 2028 | 2.53 | 0.72 |
| Distributed PV | Buyer group · clinics and workshops. Required inputs · modules inverters racking. Skills · electrician. | 2028 | 2.82 | 5.05 |
| Reduced distribution losses | Buyer group · power distributors. Required inputs · transformers and cables. Skills · electricians. | 2028 | 0.34 | 0.39 |
| Captured gas electricity | Buyer group · power distributors. Required inputs · gas gathering and generation. Skills · plant technicians. | 2028 | 0.29 | 0.28 |
| Shared labs and apprenticeships | Buyer group · workers and firms. Required inputs · tools testing and teaching. Skills · instructor. | 2028 | 5.64 | 2.77 |
| Shared business software | Buyer group · small firms. Required inputs · hosting and connectivity. Skills · software support. | 2028 | 0.70 | 0.52 |
| Visitor nights | Buyer group · visitors. Required inputs · rooms food water and sanitation. Skills · guides. | 2028 | 0.68 | 0.21 |
| Staffed childcare | Buyer group · working families. Required inputs · rooms meals and accessible facilities. Skills · early years educator. | 2028 | 0.66 | 0.12 |
| Trade processing | Buyer group · importers. Required inputs · scanning and software. Skills · customs agents. | 2048 | 1.01 | 0.32 |

These are the smaller programme invoices. They sit alongside the separate national grid and construction orders.

</details>

#### How investment responds when delivery falls short

**What stopped the order?** Each year the model checks how many technicians, training places, laboratory hours and tonnes of freight capacity the funded work required. It compares those needs with the resources available at the next opening, including the effect of completed projects. It also accounts for apprentices already training. The scarcest input gets the first expansion proposal. The proposal stops where another input would hold up the work.

**Would expanding help?** In 2032, more laboratory time could release an estimated **$554m** of work. Building and maintaining that capacity would cost **$198m a year** over its assumed life. That justified a **$1,319m** college proposal. Only **$358m** could be delivered that year. The next decision uses actual capacity. Extra college bids stopped in 2039. Freight later became the bottleneck and **$805m** of core orders still went unfilled in 2050.

**Did the extra spending help?** Across 2027–50, adding both programmes raises core work delivered by $147m compared with leaving both extra bids out. But it also leaves **935 million m³ more water** and **67 GWh more electricity** unserved. The model flags these losses for review. Before committing to the extra projects, planners should reprice their use of the same crews, equipment and lab time as the utility orders they would delay.

<details>
<summary><strong>Test college and port expansion separately</strong></summary>

| Extra bids allowed | Extra paid $m | Core work $m | Of which utilities $m | Water short, million m³ | Power short, GWh | 2050 purchases per resident $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neither | 0 | 45,227 | 35,082 | 14,912 | 185,181 | 80,246 |
| Colleges | 4,223 | 45,465 | 33,987 | 15,840 | 185,245 | 80,136 |
| Ports | 1,429 | 45,115 | 34,999 | 14,921 | 185,184 | 80,244 |
| Both | 5,316 | 45,375 | 33,920 | 15,847 | 185,248 | 80,135 |

Only the extra bids vary. Ordinary college and port orders, utility rules, financing terms and all other assumptions stay the same. The first five amounts sum annual flows over 2027–50. Core work includes renewals and excludes the extra payments. The final column is annual consumption in 2050. Higher investment spending by itself cannot establish a gain for households.

[Compare each year with the same plan without extra bids](docs/data/iraq-capacity-review.csv). A review flag identifies years with less core work or more unserved water or electricity. The comparison uses information available after the run. The original spending decisions use only earlier observations and current resources.

</details>

<details>
<summary><strong>Check each year’s diagnosis, extra investment and remaining shortfall in $ millions</strong></summary>

| Year | Prior work blocked | Input to expand | Work recoverable | Annual cost | Extra bid | Paid | Work still blocked |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2027 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2028 | 0 | none | 0 | 0 | 0 | 0 | 5,191 |
| 2029 | 5,191 | lab | 34 | 12 | 82 | 3 | 7,012 |
| 2030 | 7,012 | lab | 186 | 67 | 447 | 29 | 12,683 |
| 2031 | 12,683 | lab | 457 | 164 | 1,095 | 271 | 3,362 |
| 2032 | 3,362 | lab | 554 | 198 | 1,319 | 358 | 3,013 |
| 2033 | 3,013 | lab | 727 | 258 | 1,717 | 498 | 2,707 |
| 2034 | 2,707 | lab | 706 | 248 | 1,654 | 560 | 2,331 |
| 2035 | 2,331 | lab | 673 | 235 | 1,566 | 623 | 1,957 |
| 2036 | 1,957 | lab | 640 | 221 | 1,476 | 690 | 1,575 |
| 2037 | 1,575 | lab | 568 | 195 | 1,300 | 731 | 1,178 |
| 2038 | 1,178 | lab | 260 | 89 | 590 | 459 | 546 |
| 2039 | 546 | none | 0 | 0 | 0 | 0 | 0 |
| 2040 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2041 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2042 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2043 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2044 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2045 | 0 | none | 0 | 0 | 0 | 0 | 0 |
| 2046 | 0 | none | 0 | 0 | 0 | 0 | 1,798 |
| 2047 | 1,798 | port | 1,731 | 774 | 4,235 | 0 | 1,803 |
| 2048 | 1,803 | port | 1,733 | 758 | 4,144 | 31 | 1,087 |
| 2049 | 1,087 | port | 1,087 | 425 | 2,326 | 390 | 992 |
| 2050 | 992 | port | 970 | 364 | 1,988 | 673 | 805 |

These figures cover the local programmes. The first column of money carries forward the previous year’s blocked core work. The final column measures the current year’s shortfall against its own orders. Additional college and customs work cannot generate its own future expansion requests. Extra payments are part of the investment bills below. A bid goes forward only when the estimated value of work it could release covers annualised capital and upkeep. That is a screening rule, with no guarantee of a social return.

[Annual needs, available resources, decision and cash paid](docs/data/iraq-feedback.csv) · [All 13 programmes and their constraints](docs/data/iraq-programme-decisions.csv) · [Calculation and assumptions](national/SETTLEMENT.md#how-the-plan-responds-to-shortages)

</details>

<details>
<summary><strong>What changes for residents when the rules change?</strong></summary>

| Measure in 2050 unless stated | Earlier rules | With feedback |
| --- | ---: | ---: |
| Months short of the basket, 2027–50 | 0 | 0 |
| Annual purchases per person, $ | 82,726 | 80,135 |
| Paid hours per adult | 135.1 | 134.7 |
| Non-crude exports, $bn | 2,416.3 | 2,617.7 |
| Real GDP, $bn | 13,236.1 | 13,335.5 |
| Lowest monthly FX balance, 2027–50, $bn | 15.87 | 18.78 |
| Peak housing shortage, 2027–50, million homes | 3.386 | 3.373 |
| Public care needs met, % | 17.18 | 17.22 |
| Unserved water, million m³ | 581 | 379 |
| Unserved electricity, GWh | 284 | 239 |

Both cases reserve the basic basket first. The earlier case uses the former programme budgets, price limits, sales probabilities and a 2% monthly offer from retained producer cash. The new case uses observed shortages, competing investment bids and uncommitted output. The [replay](scripts/sector_guide.py) changes these rules together. It cannot attribute a change in purchases to one decision. The [separate distribution tests](docs/transition-income.md#what-if-producers-distribute-more-retained-cash) hold the other rules fixed.

The new run produces more for export and leaves less water and electricity unserved. Annual purchases per person fall and most care needs still go unmet. A planner would need to investigate those outcomes before deciding that higher output benefits families.

</details>

#### How much solar and water capacity would Iraq buy?

| 2028 order | Need $m | Bid $m | Paid $m | Iraqi work IQD bn | Imports $m | Constraint | 2027–31 paid $bn | 2027–50 paid $bn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Distributed solar | 35,566.45 | 5,898.81 | 1,190.45 | 464.27 | 833.31 | lab | 3.70 | 7.22 |
| Coastal desalination | 996.26 | 165.23 | 33.35 | 15.17 | 21.67 | lab | 0.34 | 1.84 |
| Leaks and reuse | 1,755.83 | 291.21 | 58.77 | 52.72 | 18.22 | lab | 0.77 | 24.86 |

**How to read these figures.** These are national orders within the local programmes budget. Utility-scale generation, storage and grid connections have their own invoices. Need prices the entire measured gap. Bid shows the portion with funding after existing commitments. The paid amount also reflects technicians, laboratory time, equipment, port space, finance and training. [Every year’s bid, renewal, payment, constraint and commissioned quantity](docs/data/iraq-utility-orders.csv) can be checked against the [national invoices](docs/data/iraq-sector-invoices.csv).

1. Measure the previous year’s unserved electricity and water. Deduct the contribution expected from newly completed grid stages at the operating grid’s measured yield. Price additional desalination against the modelled discharge allowance, then request leak repairs and reuse for the residual water gap. Include treatment electricity in the solar request.
2. Bid for the whole measured gap. Equipment lifetimes determine replacements. The model reopens uncommitted investment after payroll, continuing services, debt and earlier rail commitments. If cash falls short, the model scales bids in proportion to their cost. Existing renewals have priority for scarce inputs.
3. Check available crews, working capital, imports and equipment. Use prior automation performance to estimate remaining labour, prior shared testing contracts for lab capacity and paid training places for future crews. Verify site loads, grid integration, seasonal flows, coastal access, local distribution and environmental permissions before relying on a bid.

The calculation uses national gaps as signals. A coastal plant cannot fix a shortage inland without a network. Actual delivery in 2050 still leaves **0.38 billion m³ of water** and **0.24 TWh of electricity** unserved. The annual volume of commissioned capacity can exceed the volume actually used.

#### Where the money would go

**Nineveh and Basra in 2028.** The geographic allocation gives Nineveh 7.724% of distributed solar, equivalent to **55.55 MW**. The model puts all coastal desalination in Basra. Its **8.95 million m³/year** of new nameplate capacity could deliver **6.85 million m³/year** after downtime and distribution losses, using **36.25 GWh/year** at the assumed utilisation. Commissioning, suitable water quality and a working distribution network are essential.

<details>
<summary><strong>18 proposed regional allocations from the Basket first invoices</strong></summary>

| Site | Area | 2028 share | 2028 $m | Local IQD bn | FX $m | 2027–31 $m | 2027–50 $bn |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Food | Babil | 2.000% | 0 | 0 | 0 | 142.38 | 3.89 |
| Clothes | Hilla | 10.000% | 0.43 | 0.30 | 0.21 | 62.99 | 48.19 |
| FMCG | Baghdad | 5.000% | 0.17 | 0.12 | 0.08 | 25.20 | 28.16 |
| Robotics | Mosul | 1.000% | 1.80 | 1.01 | 1.02 | 10.85 | 0.29 |
| PV tooling | Wasit | 0.100% | 0 | 0 | 0 | 0 | 0.82 |
| Water tooling | Maysan | 0.100% | 0 | 0 | 0 | 0 | 0.62 |
| Roads | Babil then Karbala and Basra | 10.000% | 56.96 | 38.98 | 26.98 | 695.60 | 6.51 |
| Rail | Umm Qasr–Baghdad–Mosul | 10.000% | 56.65 | 38.76 | 26.83 | 1,243.73 | 11.49 |
| Solar | Nineveh | 7.724% | 91.95 | 35.86 | 64.37 | 285.71 | 0.56 |
| Desalination | Basra coast | 100.000% | 33.35 | 15.17 | 21.67 | 341.42 | 1.84 |
| Data centres | Baghdad then Erbil | 20.000% | 18.29 | 12.52 | 8.66 | 236.92 | 2.21 |
| Social media | Erbil | 10.000% | 0.35 | 0.24 | 0.16 | 50.39 | 46.24 |
| Studios | Mosul | 10.000% | 0.43 | 0.30 | 0.21 | 62.99 | 96.06 |
| AI software | Baghdad | 1.000% | 0 | 0 | 0 | 0 | 4.09 |
| Hospitality | Dhi Qar | 20.000% | 0.68 | 0.63 | 0.20 | 4.93 | 0.15 |
| Engineering | Basra | 2.000% | 0 | 0 | 0 | 0 | 3.86 |
| Science | Najaf | 10.000% | 6.63 | 8.62 | 0 | 62.56 | 145.88 |
| Technology | Erbil | 20.000% | 9.95 | 12.93 | 0 | 93.83 | 218.81 |

The 2028 columns show how the same invoice divides into Iraqi work and imports. A zero means this invoice has no funding in that year. Solar and desalination use geographic weights. The other proposals assume shares of national orders. Science and technology include purchases of services. Those shares can become very large in later years. They require local evidence before approval. A failed site returns its share to the parent programme until it qualifies again.

[Annual regional allocations and acceptance tests](docs/data/iraq-sector-sites.csv) · [Earlier Shared prosperity comparison](INVESTMENT_PLAN.md#regional-project-budgets)

</details>

#### Power and machinery for Iraqi production

| Year | New grid GW online | Machine orders $bn | Iraqi share | Finished imports $bn | Raw inputs $bn | Parts $bn | Automation managed in Iraq |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 0 | 20.33 | 0% | 20.33 | 0 | 0 | 0% |
| 2031 | 50.14 | 92.44 | 54.9% | 41.67 | 6.09 | 2.54 | 4.1% |
| 2035 | 84.70 | 183.07 | 83.6% | 29.99 | 18.37 | 7.65 | 35.3% |
| 2040 | 96.73 | 402.31 | 89.3% | 43.14 | 43.10 | 17.96 | 83.5% |
| 2050 | 119.60 | 2,145.93 | 88.6% | 245.14 | 228.10 | 95.04 | 88.7% |

The grid column counts additional capacity operating after retirements. Iraq starts with an existing electricity system. Machinery orders are annual purchases of ordinary equipment, excluding the separate factory launch packages. The Iraqi share is measured by order value, including imported inputs. The three FX columns show the remaining import bill for these orders. The last column measures the Iraqi-managed share of installed automation capacity.

**Why keep a foreign cash budget?** Even when the Iraqi share of orders rises, the total volume of machinery can grow fast enough to increase imports of materials and specialist parts. Price those inputs before approving the next round of construction.

**Can the utilities meet demand?** Check annual deliveries as well as new capacity. The power figures cover the year in terawatt-hours. The water figures cover all modelled uses, including agriculture, in billions of cubic metres.

| Year | Power demand TWh | Unserved TWh | Power supplied | Water demand bn m³ | Unmet bn m³ | Water supplied |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 169.08 | 49.03 | 71.0% | 48.71 | 1.00 | 98.0% |
| 2031 | 181.46 | 10.82 | 94.0% | 49.05 | 1.09 | 97.8% |
| 2035 | 192.23 | 0.79 | 99.6% | 48.68 | 0.91 | 98.1% |
| 2040 | 205.03 | 0.64 | 99.7% | 47.30 | 0.47 | 99.0% |
| 2050 | 230.24 | 0.24 | 99.9% | 47.14 | 0.38 | 99.2% |

A district considering a new irrigated crop or industrial park would need seasonal water and electricity measurements at the site, including the effect on existing users.

### Where AI and robotics save work

An Iraqi team could design a camera mount, assemble the controller, integrate imported components, train local technicians and service the finished line. A university laboratory could compare its published error rate with that of rival systems. A cooperative could hire the machine by the hour. Report who owns the equipment and software, which fees leave Iraq and who receives the savings.

| Task | Example unit | IQD tn | FX $bn | Gross h, m | Saved h, m | Review h, m | GWh |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Administration | Application checked | 4.83 | 0.79 | 13,570.54 | 13,394.84 | 87.64 | 70.14 |
| Accounting | Invoice reconciled | 2.66 | 0.42 | 7,485.48 | 7,388.52 | 59.58 | 53.20 |
| Law | Clause reviewed | 1.24 | 0.21 | 2,473.96 | 2,405.15 | 46.58 | 29.30 |
| Design | Drawing revision | 6.11 | 0.94 | 9,787.14 | 9,602.19 | 106.80 | 196.01 |
| Teaching | Tutorial | 5.24 | 0.98 | 9,573.37 | 9,401.90 | 104.57 | 78.34 |
| Research | Assay evaluated | 3.82 | 0.60 | 4,765.01 | 4,660.84 | 59.00 | 164.18 |
| Management | Schedule reviewed | 6.42 | 1.01 | 12,807.36 | 12,533.52 | 177.96 | 137.90 |
| Manufacturing | Part inspected | 31.60 | 4.79 | 31,703.27 | 31,324.20 | 204.94 | 1,589.26 |
| Construction | Panel fitted | 33.40 | 5.05 | 25,012.77 | 24,626.91 | 198.60 | 1,933.17 |
| Transport | Delivery leg | 24.58 | 3.81 | 18,955.79 | 18,719.75 | 122.47 | 932.09 |
| Farming | Irrigation zone checked | 20.88 | 3.15 | 16,974.86 | 16,721.35 | 143.35 | 1,074.20 |
| Care | Assisted routine | 19.75 | 3.47 | 12,667.56 | 12,352.78 | 213.63 | 432.94 |

Capital costs cover the full period. The final four columns describe 2050. Hours are in millions and electricity is in gigawatt-hours. Gross hours represent the work before substitution. Use the model’s saved hours directly. Review is already part of the task calculation. Saved hours measure changes in workload. The number of people who choose to work depends on how those hours are shared.

| Place to start | Work the system could take on | Responsibility retained by people |
| --- | --- | --- |
| Farms, workshops and depots | Scheduling irrigation, detecting defects, sorting produce, forecasting repairs and planning routes | Verify performance in local conditions, inspect exceptions and keep equipment operating |
| Homes, schools and clinics | Booking visits, accessible communication, preparing lessons, translation and routine records | Offer human assistance, resolve mistakes, protect privacy and measure time with the person receiving care |
| Small businesses and public offices | Reconcile invoices, compare quotes, prepare forms and flag missing information | Approve decisions, answer appeals and publish the time and cost saved for applicants |
| Universities and design studios | Search archives, compare designs, simulate material choices and prepare language editions | Reproduce results, check sources and pay creators for the use of their work |

### What public services would deliver

| Year | Homes missing | Care needs met | Learning hours | Cultural hours | Paid work hours |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2027 | 2,590,883 | 15.7% | 3.8 | 6.6 | 492.4 |
| 2031 | 3,373,427 | 16.5% | 4.0 | 6.9 | 148.2 |
| 2035 | 2,084,277 | 16.8% | 4.1 | 6.9 | 85.8 |
| 2040 | 0 | 17.1% | 4.1 | 6.8 | 79.3 |
| 2050 | 0 | 17.2% | 4.2 | 6.7 | 134.7 |

Learning and culture are public service hours per adult, using conventional contact times. Paid hours include adults with no paid work. The care column uses estimated need across the population. The data cannot tell us which households have a home, care, learning, mobility and leisure together. A filled service contract alone cannot answer that question.

| Public service | What residents can use | IQD tn | FX $bn |
| --- | --- | ---: | ---: |
| Care | Companionship at home, Accompanied appointments, Respite sessions, Shared play spaces, Mobility aid repairs, Neighbour meal rounds, Care service navigation, Sibling support circles | 228.44 | 34.51 |
| Learning | Neighbourhood tutoring, Travelling library, Trade mentoring, Shared practical laboratories, Adult literacy classes, Peer language exchange, Accessible lesson editions, School re-entry planning | 12.39 | 2.55 |
| Culture | Local music performances, Open-air screenings, Community film workshops, Open craft studios, Neighbourhood theatre, Poetry evenings, Bilingual literary editions, Community gallery rotations | 12.37 | 2.56 |
| Ecology | Riverbank vegetation care, Marsh reed restoration, Wetland observation training, Native plant nursery, Soil cover maintenance, Pollinator gardens, Stream condition monitoring, Marsh visitor path stewardship | 22.38 | 5.21 |
| Cooling | Reflective roof maintenance, Accessible cool rooms, Home cooling consultations, Exterior shutter service, Cooling unit upkeep, Shade tree care, Summer comfort surveys | 10.58 | 2.42 |
| Food | Shared date storage, Village produce pickups, Date grading workshops, Shared fruit drying, Irrigation leak inspections, Shared cooking sessions, Grower order matching, Local seed exchanges | 11.83 | 2.97 |
| Circular | Neighbourhood repair workshop, Accessible recycling rounds, Materials sorting practice, Reusable produce crates, Furniture refurbishment, Clothing exchanges, Salvaged tile matching, Market compost service | 12.11 | 2.76 |
| Energy | Workshop energy review, Shared device charging, Electrical maintenance placements, Solar roof servicing, Motor maintenance rounds, Appliance meter library, Flexible load scheduling, Cold room power checks | 11.98 | 2.86 |
| Mobility | Neighbourhood walking groups, Accessible trip assistance, Cycle skills sessions, Bicycle sharing, Footpath upkeep, Neighbourhood access maps, Historical connection reservations | 10.37 | 2.59 |
| Heritage | Family archive sessions, Accessible museum tours, Traditional masonry apprenticeships, Shared conservation storage, Historic house upkeep, Oral history circles, Multilingual site guides, Traditional craft fairs | 12.30 | 2.62 |
| Digital | Assisted internet access, Offline learning collections, Small firm bookkeeping practice, Device lending service, Local software support, Community language resources, Reviewed form translation, Shared audio studios | 11.12 | 3.52 |
| Civic | Public space stewardship, Travelling service desk, Meeting facilitation practice, Shared neighbourhood halls, Public lighting fault response, Neighbourhood budget forums, Service complaints follow-up, Community notice boards | 12.61 | 2.38 |

These are payments for the named services. Other public spending includes salaries, training and wider provision. Families can use the order register below to see what providers delivered and where orders went unfilled. A small order book can conceal an unmet need.

<details>
<summary><strong>All 94 contracts in 2050, including waiting volumes and paid and voluntary work</strong></summary>

| Contract | Unit | Ordered | Delivered | Waiting | Paid h, m | Voluntary h, m |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Companionship at home | visit hour | 315,865,020 | 315,865,020 | 0 | 184.06 | 160.81 |
| Accompanied appointments | return escort | 201,802,652 | 201,802,652 | 0 | 212.16 | 123.68 |
| Respite sessions | hour of cover | 307,834,553 | 307,834,553 | 0 | 267.48 | 82.63 |
| Shared play spaces | child-hour | 1,100,741,736 | 1,100,741,736 | 0 | 237.45 | 104.87 |
| Mobility aid repairs | aid returned | 318,635,766 | 318,635,766 | 0 | 207.03 | 88.23 |
| Neighbour meal rounds | meal delivered | 885,962,861 | 885,962,861 | 0 | 119.03 | 211.56 |
| Care service navigation | request resolved | 825,556,302 | 825,556,302 | 0 | 146.77 | 79.57 |
| Sibling support circles | participant session | 726,489,546 | 726,489,546 | 0 | 137.99 | 210.03 |
| Neighbourhood tutoring | learner hour | 48,254,764 | 48,254,764 | 0 | 10.58 | 11.51 |
| Travelling library | book loan | 89,599,972 | 89,599,972 | 0 | 5.32 | 7.14 |
| Trade mentoring | trainee hour | 22,219,853 | 22,219,853 | 0 | 9.69 | 4.89 |
| Shared practical laboratories | bench hour | 24,684,949 | 24,684,949 | 0 | 5.48 | 1.92 |
| Adult literacy classes | learner session | 53,871,053 | 53,871,053 | 0 | 8.98 | 7.62 |
| Peer language exchange | conversation hour | 123,560,520 | 123,560,520 | 0 | 9.87 | 66.82 |
| Accessible lesson editions | captioned lesson minute | 158,848,820 | 158,848,820 | 0 | 6.77 | 6.03 |
| School re-entry planning | plan reviewed | 24,697,604 | 24,697,604 | 0 | 12.99 | 6.40 |
| Local music performances | audience attendance | 57,556,581 | 57,556,581 | 0 | 7.75 | 7.73 |
| Open-air screenings | viewer attendance | 93,738,869 | 93,738,869 | 0 | 5.11 | 9.15 |
| Community film workshops | trainee hour | 21,594,305 | 21,594,305 | 0 | 5.55 | 4.51 |
| Open craft studios | maker session | 40,065,416 | 40,065,416 | 0 | 8.91 | 11.49 |
| Neighbourhood theatre | audience attendance | 44,363,636 | 44,363,636 | 0 | 9.94 | 9.79 |
| Poetry evenings | reader attendance | 162,560,194 | 162,560,194 | 0 | 8.82 | 34.40 |
| Bilingual literary editions | page translated | 30,351,565 | 30,351,565 | 0 | 10.86 | 6.44 |
| Community gallery rotations | visitor entry | 82,794,242 | 82,794,242 | 0 | 6.57 | 7.75 |
| Riverbank vegetation care | m² tended for one year | 115,878,746 | 115,878,746 | 0 | 15.18 | 28.69 |
| Marsh reed restoration | m² restored and inspected | 107,405,676 | 107,405,676 | 0 | 20.08 | 14.65 |
| Wetland observation training | observer hour | 98,759,784 | 98,759,784 | 0 | 14.11 | 41.61 |
| Native plant nursery | seedling established | 122,434,496 | 122,434,496 | 0 | 15.41 | 22.03 |
| Soil cover maintenance | m² under cover for one year | 273,827,799 | 273,827,799 | 0 | 12.57 | 15.79 |
| Pollinator gardens | m² garden maintained | 153,684,135 | 153,684,135 | 0 | 16.69 | 56.29 |
| Stream condition monitoring | site sample reported | 45,831,375 | 45,831,375 | 0 | 11.44 | 12.55 |
| Marsh visitor path stewardship | metre maintained for one year | 72,196,598 | 72,196,598 | 0 | 14.17 | 15.49 |
| Reflective roof maintenance | m² roof serviced | 49,635,562 | 49,635,562 | 0 | 4.87 | 2.49 |
| Accessible cool rooms | visitor hour | 60,463,389 | 60,463,389 | 0 | 4.87 | 5.67 |
| Home cooling consultations | home visit | 31,991,867 | 31,991,867 | 0 | 11.76 | 7.16 |
| Exterior shutter service | m² window protected for one year | 41,063,103 | 41,063,103 | 0 | 5.32 | 1.96 |
| Cooling unit upkeep | unit serviced | 22,146,259 | 22,146,259 | 0 | 9.88 | 2.19 |
| Shade tree care | tree maintained for one year | 17,613,906 | 17,613,906 | 0 | 8.90 | 16.20 |
| Summer comfort surveys | route segment surveyed | 58,363,361 | 58,363,361 | 0 | 7.21 | 17.68 |
| Shared date storage | ten kilograms stored for one week | 70,361,873 | 70,361,873 | 0 | 4.61 | 3.70 |
| Village produce pickups | crate delivered | 61,881,579 | 61,881,579 | 0 | 6.76 | 5.02 |
| Date grading workshops | trainee hour | 41,506,500 | 41,506,500 | 0 | 8.91 | 8.28 |
| Shared fruit drying | kilogram dried | 41,944,480 | 41,944,480 | 0 | 5.63 | 3.64 |
| Irrigation leak inspections | ten metres checked | 66,706,497 | 66,706,497 | 0 | 7.28 | 7.95 |
| Shared cooking sessions | meal prepared | 57,967,570 | 57,967,570 | 0 | 7.00 | 16.98 |
| Grower order matching | order matched | 104,633,104 | 104,633,104 | 0 | 5.34 | 6.15 |
| Local seed exchanges | seed lot exchanged | 60,353,505 | 60,353,505 | 0 | 10.40 | 15.49 |
| Neighbourhood repair workshop | item returned to use | 23,185,578 | 23,185,578 | 0 | 10.42 | 5.61 |
| Accessible recycling rounds | ten kilograms collected | 60,705,105 | 60,705,105 | 0 | 8.18 | 6.42 |
| Materials sorting practice | trainee hour | 44,996,992 | 44,996,992 | 0 | 9.21 | 7.60 |
| Reusable produce crates | crate returned and washed | 127,445,163 | 127,445,163 | 0 | 3.88 | 3.28 |
| Furniture refurbishment | chair returned | 18,164,152 | 18,164,152 | 0 | 10.38 | 6.96 |
| Clothing exchanges | garment reissued | 101,145,477 | 101,145,477 | 0 | 8.69 | 23.07 |
| Salvaged tile matching | m² reusable tile matched | 57,747,283 | 57,747,283 | 0 | 7.19 | 4.34 |
| Market compost service | ten kilograms of organics processed | 80,182,158 | 80,182,158 | 0 | 7.04 | 9.18 |
| Workshop energy review | workshop review | 28,399,534 | 28,399,534 | 0 | 9.51 | 4.53 |
| Shared device charging | device charged | 192,850,421 | 192,850,421 | 0 | 4.35 | 6.46 |
| Electrical maintenance placements | trainee hour | 28,743,399 | 28,743,399 | 0 | 8.60 | 3.00 |
| Solar roof servicing | kW inspected | 40,981,902 | 40,981,902 | 0 | 8.42 | 2.64 |
| Motor maintenance rounds | motor serviced | 18,040,410 | 18,040,410 | 0 | 9.66 | 2.14 |
| Appliance meter library | meter loan week | 138,784,862 | 138,784,862 | 0 | 7.68 | 20.17 |
| Flexible load scheduling | business schedule reviewed | 79,352,561 | 79,352,561 | 0 | 5.71 | 8.05 |
| Cold room power checks | cold room inspection | 21,961,042 | 21,961,042 | 0 | 8.41 | 2.49 |
| Neighbourhood walking groups | accompanied trip | 90,550,185 | 90,550,185 | 0 | 12.42 | 32.01 |
| Accessible trip assistance | boarding assisted | 66,075,268 | 66,075,268 | 0 | 11.44 | 4.42 |
| Cycle skills sessions | rider lesson | 37,167,317 | 37,167,317 | 0 | 9.77 | 7.46 |
| Bicycle sharing | bicycle trip | 82,750,850 | 82,750,850 | 0 | 3.99 | 4.03 |
| Footpath upkeep | metre of path maintained | 35,591,509 | 35,591,509 | 0 | 5.38 | 3.22 |
| Neighbourhood access maps | destination checked | 90,758,062 | 90,758,062 | 0 | 7.82 | 31.06 |
| Historical connection reservations | booking completed | 152,907,631 | 152,907,631 | 0 | 4.55 | 2.46 |
| Family archive sessions | record catalogued | 57,452,062 | 57,452,062 | 0 | 7.49 | 12.58 |
| Accessible museum tours | visitor attendance | 69,913,042 | 69,913,042 | 0 | 8.76 | 7.92 |
| Traditional masonry apprenticeships | trainee hour | 24,597,772 | 24,597,772 | 0 | 9.51 | 3.04 |
| Shared conservation storage | object stored for one year | 24,039,234 | 24,039,234 | 0 | 3.89 | 1.77 |
| Historic house upkeep | m² inspected and maintained | 26,603,747 | 26,603,747 | 0 | 7.60 | 3.96 |
| Oral history circles | recorded interview | 24,796,135 | 24,796,135 | 0 | 9.78 | 20.78 |
| Multilingual site guides | guide entry revised | 28,111,027 | 28,111,027 | 0 | 10.15 | 6.52 |
| Traditional craft fairs | visitor attendance | 61,235,200 | 61,235,200 | 0 | 7.93 | 11.07 |
| Assisted internet access | assisted session | 50,490,931 | 50,490,931 | 0 | 7.53 | 6.46 |
| Offline learning collections | offline pack delivered | 89,625,200 | 89,625,200 | 0 | 5.72 | 8.93 |
| Small firm bookkeeping practice | trainee hour | 42,231,716 | 42,231,716 | 0 | 6.15 | 6.18 |
| Device lending service | device loan week | 35,965,460 | 35,965,460 | 0 | 2.44 | 2.25 |
| Local software support | issue resolved | 36,369,456 | 36,369,456 | 0 | 7.07 | 4.68 |
| Community language resources | text entry checked | 137,082,289 | 137,082,289 | 0 | 6.76 | 35.38 |
| Reviewed form translation | form page translated | 47,752,382 | 47,752,382 | 0 | 6.29 | 2.75 |
| Shared audio studios | studio hour | 26,528,499 | 26,528,499 | 0 | 4.86 | 4.61 |
| Public space stewardship | hour of shared site care | 42,808,659 | 42,808,659 | 0 | 12.44 | 29.20 |
| Travelling service desk | request handled | 36,064,926 | 36,064,926 | 0 | 8.82 | 5.38 |
| Meeting facilitation practice | participant hour | 61,053,081 | 61,053,081 | 0 | 10.18 | 13.28 |
| Shared neighbourhood halls | visitor hour | 65,266,154 | 65,266,154 | 0 | 3.33 | 3.84 |
| Public lighting fault response | fault resolved | 18,482,910 | 18,482,910 | 0 | 9.19 | 2.74 |
| Neighbourhood budget forums | participant session | 78,636,753 | 78,636,753 | 0 | 8.72 | 23.60 |
| Service complaints follow-up | case followed up | 57,987,018 | 57,987,018 | 0 | 8.70 | 8.54 |
| Community notice boards | notice posted and checked | 122,885,710 | 122,885,710 | 0 | 9.18 | 20.72 |

Waiting is the gap between ordered and delivered units in this year. The last two columns show millions of hours. Do not add visits to courses, trips or square metres.

</details>

#### Shared laboratories, research, culture and the environment

| Partnership | IQD tn | FX $bn | What would show that the money worked? |
| --- | --- | --- | --- |
| Ecosystem restoration and stewardship | 3,605.49 | 873.43 | Track survival of replanted areas and water use through the dry season. Publish access and maintenance costs. |
| Open science and visiting researchers | 1,442.20 | 349.37 | Show which datasets, methods and training places stay in Iraq. Ask another laboratory to reproduce the result. |
| Shared technology and testing facilities | 1,081.65 | 262.03 | Record prototype turnaround, affordable hours for small workshops and tests accepted by buyers. |
| Cultural access and international exchanges | 1,081.65 | 262.03 | Report first-time audiences, accessible performances, fees paid to Iraqi makers and return bookings. |

These producer contributions are included in the public services budget. The last column proposes evidence that residents and funding bodies could request. The model records the payment alone.

### What people could do in their free time

These 14 proposals give residents a place to play, meet, create or study. A successful activity could also support local workshops, a show, a game or a new service. Its value to residents does not depend on an overseas sale.

| Activity and setting | What happens there | Possible follow-on business | IQD bn | FX $m | Uses, m |
| --- | --- | --- | ---: | ---: | ---: |
| **Confluence league** · Neighbourhood courts | Two teams take the ball through both coloured river lanes before scoring in a shared delta. Walking and seated divisions play with the same scoring rule. Run family rounds on Friday mornings. | Sell league formats, team kits under separate invoices, broadcast rights and coaching materials. The model counts rights only. | 7,350.69 | 1,125.42 | 180.58 |
| **The Courtyard Circuit** · Mosul, Basra and local clubs | Mixed-generation teams rotate through precision rolling, tile placement and a memory relay. Each round rewards a different player. Offer an indoor summer season. | License tournament rules, scoreboards and televised finals to overseas clubs. | 4,679.34 | 716.43 | 106.41 |
| **Neighbourhood channels** · Community media cooperatives | An Iraqi social network for neighbourhood events, family reservations, co-created videos and local clubs. Private family groups, no public child location, chronological feeds and visible creator payments. | License the community platform abroad and sell separate diaspora subscriptions. | 383.22 | 58.67 | 23.86 |
| **The House of Many Endings** · Family studios and cinemas | Families choose how a live animation, story or puppet performance ends. Return to film a different scene with local actors. | Distribute Iraqi animation, subtitles, touring productions and licensed story worlds. | 5,154.45 | 789.17 | 87.07 |
| **The Builders’ Courtyard** · Old Mosul, Baghdad and Basra | Assemble a scale courtyard, move its shade screens and compare temperatures. Take a street walk with a craftsperson and design a small room to take home. | License interactive design galleries and climate-responsive architecture exhibits. | 4,258.02 | 651.92 | 46.43 |
| **A Day at Ur** · Dhi Qar and satellite museums | Choose a time period, work with replica tablets and seals, and compare evidence with alternative reconstructions. Use satellite galleries and tactile models away from fragile remains. | Sell museum and school licences, interactive books and travelling replica exhibitions. | 3,612.60 | 553.10 | 38.70 |
| **Routes of hospitality** · Host-led cultural centres | With custodians, offer optional accessible oral histories, calligraphy, communal kitchens and orientation outside worship. Prayer, volunteer hospitality and access to sacred practice remain free in this proposal. | Offer opt-in language, accessibility and heritage interpretation licences. Exclude donations, worship and volunteer meals. | 1,958.69 | 299.88 | 35.47 |
| **Marsh field clubs** · Southern wetlands and city nature rooms | Learn bird calls, trace a water route or adopt a habitat observation plot. Use live remote rooms when a site is closed. Local stewards set the route and limits. | Offer remote field classes, licensed nature curricula and guide training. | 3,184.10 | 487.50 | 37.41 |
| **The Palm Kitchen** · Farms and neighbourhood kitchens | Grow herbs, cook a regional recipe, trade family stories and make a labelled take-home product. Use a different governorate each month. | License family kitchen franchises and festival formats. Packaged food shipped abroad stays in the food account. | 2,388.98 | 365.76 | 58.04 |
| **Night of the Two Rivers** · Seasonal public stages | Link musicians, poets and projection artists in evening performances. Families record a rhythm or story and hear it return in a later performance. | Sell concerts abroad and separately licensed recordings, scores and performance formats. | 4,777.95 | 731.52 | 64.49 |
| **City of Makers** · Libraries and youth workshops | Teams build a model neighbourhood, test it for heat and accessibility, then improve the design together. Publish a family challenge every month. | License challenge packs, teacher training and travelling science centres. | 5,002.06 | 765.83 | 70.94 |
| **Nine Cities game studio** · Regional creative studios | Play a cooperative city-building game based on trade, ecology and archaeology. Local museums host shared quests with offline alternatives. | Publish games, expansions, localisation and international studio licences. | 1,032.68 | 158.11 | 16.77 |
| **Rooftop sky nights** · Samawah and regional sky parks | Build a star map, try a telescope and follow a seasonal family sky trail with low-light or indoor sessions. | Sell digital planetarium shows and multilingual school subscriptions. | 1,945.24 | 297.82 | 20.64 |
| **River gardens and play streets** · Every governorate | Open shaded free play, accessible splash gardens, evening markets and repair pop-ups. Charges apply to optional workshops, concessions and commissioned programmes. | License play installations and inclusive park design. Local property gains are excluded. | 9,896.54 | 1,515.20 | 206.38 |

Here the venue budgets use **billions of IQD and millions of US dollars** across the full period. Uses are millions of resident visits or sessions in 2050. One person can attend many times. Venue investments are included in construction. Household sales, tourist spending and overseas rights already have their own accounts.

### How to serve different visitors

| Itinerary | What to provide | IQD tn | FX $bn | Trips, m | Sales $bn |
| --- | --- | ---: | ---: | ---: | ---: |
| **Pilgrimage** · Najaf and Karbala | Accessible lodgings, station transfers, shaded queues and multilingual hosts | 8.73 | 1.37 | 3.58 | 1.65 |
| **Archaeology** · Ur, Uruk and Babylon | Timed entry, conservator-led routes, replicas and interpretation centres | 2.49 | 0.39 | 1.10 | 1.19 |
| **Architecture and crafts** · Mosul and Erbil | Courtyard stays, artisan studios and guided neighbourhood walks | 2.42 | 0.38 | 1.29 | 0.95 |
| **Food and fashion** · Baghdad and Babil | Market kitchens, tailoring workshops and date farm tours | 2.66 | 0.42 | 1.47 | 1.12 |
| **Marsh ecology** · Chibayish and the southern marshes | Small boats, local naturalists, waste return and seasonal closures | 0.17 | 0.03 | 0.11 | 0.06 |
| **Mountain and family holidays** · Duhok and Sulaymaniyah | Family rooms, trail shuttles, accessible recreation and rescue provision | 4.66 | 0.73 | 1.41 | 1.23 |
| **Diaspora visits** · Baghdad, Basra and regional towns | Family apartments, rail transfers and genealogy workshops | 5.41 | 0.85 | 1.56 | 1.31 |
| **Music, sport and festivals** · Basra and Baghdad | Performance spaces, event trains, ticketing and late transport | 1.88 | 0.29 | 0.75 | 0.54 |
| **Business and learning** · Baghdad, Erbil and Basra | Exhibition halls, interpreting, studio visits and conference hotels | 4.19 | 0.66 | 1.84 | 2.13 |

Trips and gross sales are annual 2050 results. Route investment sits inside tourism and hospitality. Overseas management fees belong to a separate business. A pilgrim attending a performance on a package tour generates one itinerary sale. A separately licensed broadcast can earn additional revenue.

### Services Iraq could sell abroad

**21 of 30 service categories receive dedicated export investment.** The first customer might be a foreign distributor, school, hotel operator, studio or engineering firm. A contract should identify the local team, the foreign fees it pays and what would prompt the customer to renew.

| Market | Examples for a first order | What it could lead to | Who would have to buy again? |
| --- | --- | --- | --- |
| **Tourism & hospitality**<br><em>Export investment from 2033</em> | Bookable itineraries with lodging, local meals, guides and connections | Sell return trips and off-season packages through overseas operators | Operators reconcile occupied nights, local supplier payments and cancellations |
| **Medical travel**<br><em>No dedicated export investment</em> | Coordinated appointments, interpreting, accommodation and follow-up | Offer provider networks and cross-border referral administration | Licensed providers verify outcomes, consent and spare capacity for residents |
| **AI & software products**<br><em>Export investment from 2032</em> | Arabic and Kurdish speech tools, accounts software, crop planning and inspection systems | Sell maintained business applications and local-language interfaces | Foreign firms renew after measuring errors, support time and computing costs |
| **Cloud platforms & simulation**<br><em>No dedicated export investment</em> | Factory twins, energy simulations, climate models and training environments | License simulation libraries and managed applications | Engineering offices pay for repeat runs with measured accuracy and hosting costs |
| **Engineering & architecture**<br><em>Export investment from 2035</em> | Courtyard housing designs, cooling retrofits, water networks and factory layouts | License component libraries and sell construction supervision | Developers check built cost, water use and measured indoor comfort |
| **Licensing & industrial IP**<br><em>Export investment from 2035</em> | Machine drawings, design libraries, process controls and software rights | Create a licensing office and distribute audited royalties to inventors | Licensees pay for use in a second territory or production run |
| **Logistics & distribution**<br><em>No dedicated export investment</em> | Consolidated freight, bonded storage, cold distribution and returns | Offer tracking subscriptions and regional fulfilment contracts | Merchants confirm delivered cost, customs time, damage and return loads |
| **Aviation, marine & industrial repair**<br><em>No dedicated export investment</em> | Civil equipment overhaul, vessel service and airport ground equipment support | Sell maintenance planning and short-term replacement equipment | Fleet operators verify qualifications, turnaround and repeat service orders |
| **Higher education & learning**<br><em>Export investment from 2035</em> | Engineering courses, immersive history classes, translation and technical placements | License courses and teaching laboratories to institutions abroad | Partner schools renew based on completion and demonstrated skills |
| **Books, publishing & information**<br><em>Export investment from 2032</em> | Bilingual editions, audiobooks, archaeological field guides and school atlases | Syndicate teaching rights, accessible editions and paid research archives | Publishers report paid copies, refunds and author royalties by territory |
| **Finance & insurance services**<br><em>Export investment from 2036</em> | Trade settlement, merchant accounts, freight cover and claims administration | Offer licensed transaction services for regional sellers | Regulated partners reconcile fees after losses, reserves and compliance costs |
| **Professional & business services**<br><em>Export investment from 2034</em> | Bookkeeping, multilingual customer support, design production and procurement support | Run shared service centres and subscription administration | Clients renew after checking turnaround, error rates and confidentiality |
| **International construction contracting**<br><em>Export investment from 2035</em> | Project management, modular schools, water works and cooling installations abroad | Offer facilities management and long-term building upgrades | Clients sign completion records and release payment after defects are corrected |
| **Rail operations & lifecycle services**<br><em>Export investment from 2038</em> | Timetabling, depot planning, freight booking and asset inspection systems | Sell maintenance forecasts and training to foreign operators | Operators verify on-time deliveries and cost per wagon journey |
| **Data centres & compute hosting**<br><em>No dedicated export investment</em> | Managed hosting, research computing and rendering for studios | Offer reserved computing time, data storage and support | Tenants contract capacity after power, cooling, chip renewal and uptime checks |
| **International telecommunications**<br><em>No dedicated export investment</em> | Wholesale connectivity, roaming and managed business links | Sell redundant regional connections and monitoring | Carriers verify availability and contracted traffic net of purchased transit |
| **Commercial space launch services**<br><em>No dedicated export investment</em> | Civil payload coordination and customer services through qualified partners | Test demand for mission scheduling and research support | Require binding civilian bookings and regulatory approval before any commitment |
| **Satellite services & Earth observation**<br><em>No dedicated export investment</em> | Purchased imagery interpreted for farms, flood mapping and urban planning | Offer crop, heat and land-use monitoring subscriptions | Customers validate maps against field observations and renew |
| **Orbital research & space travel**<br><em>No dedicated export investment</em> | University research placements and educational experiences with external providers | Explore international research partnerships | Universities must obtain independent approval and fund recurring demand |
| **Film, animation & television**<br><em>Export investment from 2032</em> | Original historical drama, documentaries, animation, dubbing and post-production | Build catalogues, license characters and sell studio services | Distributors pay for territories after production costs and creator shares |
| **Music, visual arts & performance**<br><em>Export investment from 2032</em> | Recordings, live productions, exhibitions and touring programmes | License soundtracks, stage formats and digital collections | Presenters reconcile attendance, artist fees and rights payments |
| **Games & interactive media**<br><em>Export investment from 2032</em> | Original games, archaeology experiences and interactive museum installations | License learning editions, localisation services and exhibition software | Players return after launch and museums renew paid installations |
| **International sport & live events**<br><em>Export investment from 2036</em> | New leagues, coaching formats, family competitions and broadcast production | Sell event licences, tournament software and international rights | Organisers verify paid renewals separately from tourism and equipment sales |
| **Independent research & design labs**<br><em>Export investment from 2048</em> | Contract materials testing, cooling research, accessibility studies and prototypes | Spin out equipment firms and license independently reproduced results | Industrial clients pay for follow-up work after a reproducible trial |
| **Standards, inspection & certification**<br><em>Export investment from 2035</em> | Food traceability, metrology, materials testing and factory audits | Offer accredited regional testing and recurring quality programmes | Importers recognise the certificate and renew inspection contracts |
| **Legal, translation & arbitration**<br><em>Export investment from 2035</em> | Contract translation, rights clearance and multilingual dispute administration | Build terminology libraries and cross-border support practices | Qualified partners verify jurisdiction, turnaround and paid repeat cases |
| **International retail & franchises**<br><em>Export investment from 2035</em> | Iraqi restaurants, bakery concepts, clothing stores and homeware showrooms | License operating manuals and train foreign franchise teams | Each outlet demonstrates repeat local customers after rent and royalties |
| **Remote health services**<br><em>Export investment from 2038</em> | Interpreter-supported consultation, referrals and approved remote follow-up | Provide care coordination and licensed professional education | Providers audit consent, continuity and response times for local patients |
| **Carbon, ecosystem & restoration services**<br><em>Export investment from 2035</em> | Habitat surveys, water accounting, shade planning and restoration monitoring | Export verified ecological measurement and site management services | Buyers fund independently checked recovery with local community consent |
| **Hospitality management exports**<br><em>Export investment from 2036</em> | Operate hotels, restaurants, attractions and booking services abroad | Sell training, purchasing and management contracts | Owners renew management fees separately from domestic guest receipts |

**How many customers?** For products with a quoted unit price the model compares the offer with its reference price when estimating renewals, winning new orders and deciding what capacity to build. The [export register](docs/data/iraq-sector-exports.csv) gives new and repeat paid unit equivalents where a price exists. These are implied volumes. A subscription count can include several contracts held by one customer. Destination-level buyer evidence remains outstanding.

<details>
<summary><strong>All 30 service markets by location, first investment, IQD, FX, sales and bid outcome</strong></summary>

| Export line | Candidate area | First spend | IQD tn | FX $bn | 2050 sales $bn | 2050 net FX $bn | 2050 bid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Tourism & hospitality | Baghdad, Najaf, Karbala and regional hosts | 2033 | 32.59 | 5.11 | 10.17 | 8.90 | No capacity gap |
| Medical travel | Baghdad, Erbil and university centres | — | 0 | 0 | 0 | 0 | Outranked |
| AI & software products | Baghdad, Erbil and university centres | 2032 | 473.68 | 45.01 | 462.84 | 410.31 | Funded |
| Cloud platforms & simulation | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Outranked |
| Engineering & architecture | Umm Qasr, Baghdad, Baiji and Mosul | 2035 | 224.24 | 20.67 | 192.77 | 171.72 | Funded |
| Licensing & industrial IP | Baghdad, Erbil and university centres | 2035 | 174.72 | 16.05 | 121.22 | 108.18 | Funded |
| Logistics & distribution | Umm Qasr, Baghdad, Baiji and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Aviation, marine & industrial repair | Umm Qasr, Baghdad, Baiji and Mosul | — | 0 | 0 | 0 | 0 | Outranked |
| Higher education & learning | Baghdad, Erbil and university centres | 2035 | 164.90 | 15.18 | 115.27 | 102.85 | Funded |
| Books, publishing & information | Baghdad and Mosul | 2032 | 169.10 | 16.04 | 153.20 | 137.10 | Funded |
| Finance & insurance services | Baghdad, Erbil and university centres | 2036 | 144.64 | 13.23 | 128.72 | 114.37 | Funded |
| Professional & business services | Baghdad, Erbil and university centres | 2034 | 121.66 | 11.42 | 133.73 | 118.45 | Funded |
| International construction contracting | Umm Qasr, Baghdad, Baiji and Mosul | 2035 | 280.91 | 25.82 | 152.05 | 132.48 | Funded |
| Rail operations & lifecycle services | Umm Qasr, Baghdad, Baiji and Mosul | 2038 | 76.17 | 6.96 | 41.14 | 36.20 | Funded |
| Data centres & compute hosting | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Outranked |
| International telecommunications | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Outranked |
| Commercial space launch services | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Inactive |
| Satellite services & Earth observation | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Inactive |
| Orbital research & space travel | Baghdad and Basra | — | 0 | 0 | 0 | 0 | Inactive |
| Film, animation & television | Baghdad and Mosul | 2032 | 45.09 | 4.36 | 34.36 | 30.27 | Funded |
| Music, visual arts & performance | Baghdad and Mosul | 2032 | 23.48 | 2.27 | 22.90 | 20.33 | Funded |
| Games & interactive media | Baghdad and Mosul | 2032 | 65.41 | 6.17 | 56.60 | 50.43 | Funded |
| International sport & live events | Baghdad, Najaf, Karbala and regional hosts | 2036 | 36.76 | 3.38 | 22.47 | 19.78 | Funded |
| Independent research & design labs | Baghdad, Erbil and university centres | 2048 | 44.34 | 4.04 | 13.06 | 11.18 | Funded |
| Standards, inspection & certification | Baghdad, Erbil and university centres | 2035 | 55.88 | 5.15 | 39.03 | 34.57 | Funded |
| Legal, translation & arbitration | Baghdad, Erbil and university centres | 2035 | 29.63 | 2.73 | 32.53 | 29.09 | Funded |
| International retail & franchises | Baghdad, Najaf, Karbala and regional hosts | 2035 | 71.07 | 6.55 | 68.78 | 60.43 | Funded |
| Remote health services | Baghdad, Erbil and university centres | 2038 | 46.27 | 4.23 | 27.01 | 24.15 | Funded |
| Carbon, ecosystem & restoration services | Baghdad, Erbil and university centres | 2035 | 39.22 | 3.61 | 24.95 | 22.01 | Funded |
| Hospitality management exports | Baghdad, Najaf, Karbala and regional hosts | 2036 | 42.03 | 3.85 | 40.63 | 36.60 | Funded |

First spend is the first capital invoice for export capacity. A dash means none. Net FX deducts imported production inputs and selling costs before capital and debt service. The final column describes only the 2050 investment decision. An existing plant can keep selling without a new order. Outranked means other bids took priority. Above rival means the delivered cost exceeded the competing quote. Inactive lines have no qualifying quote.

</details>

### What to check before expanding

| When | Who brings the evidence | Decision |
| --- | --- | --- |
| 2027–28 | Municipalities, households, farm groups and buyers identify shortages. Engineers inspect idle sites and price connections. | Place pilot orders against signed requirements. Secure the foreign parts, maintenance plan, training and working cash. |
| 2029–31 | Buyers inspect first production lots. Utilities report outages and water use. Workers and residents report hours, prices and access. | Expand a line that delivers reliably. Repair bottlenecks or reassign a stalled site. Check whether housing and care are keeping pace. |
| 2032–35 | Suppliers present bids for local machinery and service exports. Finance teams show debt service, import bills and repeat customers. | Compare a domestic replacement with the delivered import. Retain access to specialist components while local firms learn. |
| 2036–40 | Export teams report cash received after imported inputs and selling costs. Operators demonstrate uptime with fewer paid shifts. | Renew contracts, qualify new products and test reduced hours against missed essentials, public service gaps and foreign cash. |
| 2041–50 | Residents, independent auditors and local authorities review assets, repairs, ecological effects, access and distribution. | Replace worn equipment, release shared facilities to new creators and publish the effect on real purchases, health, learning and free time. |

[Back to the sector guide](#iraqs-economy-on-one-page) · [Basket First results](NATIONAL_RECORD.md#covering-the-basket-from-january-2027) · [Reference investment calendar](INVESTMENT_PLAN.md#annual-investment-plan) · [Alternative financing](NATIONAL_RECORD.md#when-should-iraq-borrow)

**Comparing budgets.** The following sections use several other investment and payment rules. The detailed reference budgets use Shared prosperity unless labelled otherwise. Compare scenarios separately.

<!-- end sector-guide -->
