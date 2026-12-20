# From imported products to Iraqi deliveries

[Run Make in Iraq](https://modernecotech.github.io/cylinder_seal/#import-replacement) · [Read the plan and sources](LOCAL_SUPPLY.md) · [Change the experiment](experiments/local.json)

The first two tables show observations. All later tables show national scenarios. Money is in millions of US dollars unless the column specifies another unit. Values round independently. Rebuild with `node web/local-report.mjs` after building the planner in Rust.

## What Iraq paid abroad

Nominal USD. The combined column adds FOB goods and services. Private consumption and private capital are parts of FOB goods. Travel is part of services. The two preliminary quarters cover only the first half of 2026.

| Period | CIF goods | FOB goods | Services | Combined | Private consumption | Private capital | Government goods | Travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 87,410 | 74,299 | 30,219 | 104,517 | 15,653 | 46,960 | 11,686 | 11,502 |
| 2025 | 84,180 | 71,553 | 26,886 | 98,439 | 16,143 | 48,428 | 6,982 | 8,760 |
| 2026 Q1 | 10,266 | 8,726 | 4,952 | 13,678 | 1,895 | 5,684 | 1,148 | 2,455 |
| 2026 Q2 | 16,259 | 13,820 | 5,579 | 19,399 | 3,099 | 9,296 | 1,425 | 1,724 |

## Check both sides of a shipment

Nominal USD millions. Iraqi customs values include freight and insurance. Partner declarations use the exporting side’s FOB value. “Same” uses only reporters present in both years for that product. Each row belongs to a broader chapter. Never add it to that chapter or to a CBI total.

| HS heading | Iraq 2024 | Exporters 2024 | 2024 count | Exporters 2025 | 2025 count | Same count | Same 2024 | Same 2025 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8703 · Passenger cars | 3,122 | 3,401 | 38 | 2,836 | 30 | 28 | 3,399 | 2,816 |
| 8704 · Goods vehicles | 352 | 541 | 37 | 691 | 33 | 27 | 534 | 691 |
| 8701 · Tractors incl. road | 4 | 85 | 47 | 66 | 41 | 37 | 84 | 57 |
| 8705 · Special vehicles | 94 | 118 | 27 | 196 | 25 | 20 | 113 | 194 |
| 8432 · Soil preparation | 5 | 31 | 18 | 18 | 22 | 16 | 31 | 18 |
| 8433 · Harvesting and grading | 12 | 80 | 31 | 56 | 22 | 18 | 77 | 56 |
| 8716 · Trailers and other unpowered vehicles | 6 | 63 | 37 | 59 | 32 | 27 | 60 | 59 |
| 8429 · Earthmovers | 43 | 127 | 50 | 110 | 41 | 39 | 125 | 109 |
| 8415 · Air conditioning | 191 | 1,138 | 36 | 1,120 | 31 | 25 | 1,131 | 1,120 |
| 8502 · Generating sets | 16 | 264 | 31 | 360 | 25 | 19 | 220 | 271 |
| 8708 · Vehicle parts | 610 | 579 | 50 | 579 | 44 | 42 | 564 | 579 |
| 3004 · Packaged medicaments | 212 | 1,140 | 57 | 862 | 56 | 49 | 951 | 861 |
| 1006 · Rice | 482 | 1,643 | 18 | 1,362 | 11 | 11 | 1,643 | 1,362 |
| 9403 · Other furniture and parts | 113 | 739 | 54 | 830 | 48 | 44 | 733 | 830 |

## Test one decision at a time

Constant 2024 prices. Cases 1 to 48 share the expanded rail plans. Compare 47 with 43 for the household rule, 39 for car decisions, 45 for investment, 15 for the fleet order and 48 for imported raw material content. Case 0 retains the original national settings. Full 2027–2050 gap counts accompany 2050 values. Extra orders are conditional on actual supply and separate from the common share.

| Case | Fleet multiple | Car response | Households first | Later investment % | Raw % | Common IQD¹ | Extra IQD¹ | Annual purchases $ per person | Imports | Trade balance | Basic gap months | Wider gap months |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | No | No | 52 | 12 | 2,222,368 | 3,452,084 | 79,629 | 898,746 | 615,387 | 0 | 130 |
| 1 | 0 | No | No | 52 | 12 | 2,195,724 | 3,388,424 | 78,368 | 873,326 | 615,629 | 0 | 127 |
| 2 | 0 | No | No | 52 | 6 | 1,968,646 | 3,011,558 | 72,130 | 949,776 | 587,344 | 0 | 128 |
| 3 | 0 | No | No | 56 | 12 | 2,492,490 | 4,144,925 | 92,166 | 1,050,658 | 643,706 | 0 | 124 |
| 4 | 0 | No | No | 56 | 6 | 2,438,685 | 3,924,506 | 89,801 | 991,711 | 739,984 | 0 | 127 |
| 5 | 0 | No | Yes | 52 | 12 | 2,202,671 | 3,438,436 | 78,566 | 874,681 | 613,065 | 0 | 127 |
| 6 | 0 | No | Yes | 52 | 6 | 1,981,562 | 3,066,983 | 72,464 | 947,475 | 588,381 | 0 | 127 |
| 7 | 0 | No | Yes | 56 | 12 | 2,507,052 | 4,207,272 | 92,518 | 1,047,767 | 645,405 | 0 | 124 |
| 8 | 0 | No | Yes | 56 | 6 | 2,452,795 | 3,987,561 | 90,154 | 989,103 | 741,244 | 0 | 127 |
| 9 | 0 | Yes | No | 52 | 12 | 2,194,819 | 3,387,607 | 78,353 | 874,065 | 615,144 | 0 | 126 |
| 10 | 0 | Yes | No | 52 | 6 | 1,968,867 | 3,012,274 | 72,143 | 949,784 | 587,556 | 0 | 126 |
| 11 | 0 | Yes | No | 56 | 12 | 2,492,778 | 4,145,828 | 92,181 | 1,050,654 | 643,878 | 0 | 124 |
| 12 | 0 | Yes | No | 56 | 6 | 2,439,150 | 3,926,260 | 89,825 | 991,985 | 740,002 | 0 | 127 |
| 13 | 0 | Yes | Yes | 52 | 12 | 2,203,023 | 3,439,372 | 78,584 | 874,725 | 613,336 | 0 | 127 |
| 14 | 0 | Yes | Yes | 52 | 6 | 1,974,811 | 3,060,895 | 72,310 | 950,600 | 585,129 | 0 | 128 |
| 15 | 0 | Yes | Yes | 56 | 12 | 2,507,319 | 4,208,095 | 92,533 | 1,047,764 | 645,584 | 0 | 124 |
| 16 | 0 | Yes | Yes | 56 | 6 | 2,453,322 | 3,988,929 | 90,179 | 989,219 | 741,457 | 0 | 127 |
| 17 | 1 | No | No | 52 | 12 | 2,195,724 | 3,388,424 | 78,368 | 873,327 | 615,629 | 0 | 127 |
| 18 | 1 | No | No | 52 | 6 | 1,968,648 | 3,011,561 | 72,130 | 949,777 | 587,345 | 0 | 128 |
| 19 | 1 | No | No | 56 | 12 | 2,492,490 | 4,144,925 | 92,166 | 1,050,658 | 643,706 | 0 | 124 |
| 20 | 1 | No | No | 56 | 6 | 2,438,687 | 3,924,509 | 89,801 | 991,711 | 739,984 | 0 | 127 |
| 21 | 1 | No | Yes | 52 | 12 | 2,202,671 | 3,438,436 | 78,566 | 874,681 | 613,065 | 0 | 127 |
| 22 | 1 | No | Yes | 52 | 6 | 1,981,562 | 3,066,984 | 72,464 | 947,475 | 588,381 | 0 | 127 |
| 23 | 1 | No | Yes | 56 | 12 | 2,507,052 | 4,207,272 | 92,518 | 1,047,767 | 645,405 | 0 | 124 |
| 24 | 1 | No | Yes | 56 | 6 | 2,452,796 | 3,987,562 | 90,154 | 989,103 | 741,244 | 0 | 127 |
| 25 | 1 | Yes | No | 52 | 12 | 2,194,819 | 3,387,608 | 78,353 | 874,065 | 615,144 | 0 | 126 |
| 26 | 1 | Yes | No | 52 | 6 | 1,968,869 | 3,012,277 | 72,143 | 949,784 | 587,556 | 0 | 126 |
| 27 | 1 | Yes | No | 56 | 12 | 2,492,778 | 4,145,829 | 92,181 | 1,050,654 | 643,878 | 0 | 124 |
| 28 | 1 | Yes | No | 56 | 6 | 2,439,152 | 3,926,263 | 89,826 | 991,985 | 740,002 | 0 | 127 |
| 29 | 1 | Yes | Yes | 52 | 12 | 2,203,023 | 3,439,372 | 78,584 | 874,725 | 613,336 | 0 | 127 |
| 30 | 1 | Yes | Yes | 52 | 6 | 1,974,812 | 3,060,895 | 72,310 | 950,600 | 585,129 | 0 | 128 |
| 31 | 1 | Yes | Yes | 56 | 12 | 2,507,319 | 4,208,095 | 92,533 | 1,047,764 | 645,584 | 0 | 124 |
| 32 | 1 | Yes | Yes | 56 | 6 | 2,453,322 | 3,988,930 | 90,179 | 989,219 | 741,457 | 0 | 127 |
| 33 | 4 | No | No | 52 | 12 | 2,195,722 | 3,388,422 | 78,368 | 873,329 | 615,627 | 0 | 127 |
| 34 | 4 | No | No | 52 | 6 | 1,968,652 | 3,011,571 | 72,130 | 949,780 | 587,345 | 0 | 128 |
| 35 | 4 | No | No | 56 | 12 | 2,492,490 | 4,144,926 | 92,166 | 1,050,658 | 643,706 | 0 | 124 |
| 36 | 4 | No | No | 56 | 6 | 2,438,694 | 3,924,521 | 89,801 | 991,713 | 739,985 | 0 | 127 |
| 37 | 4 | No | Yes | 52 | 12 | 2,202,671 | 3,438,436 | 78,566 | 874,681 | 613,065 | 0 | 127 |
| 38 | 4 | No | Yes | 52 | 6 | 1,981,563 | 3,066,985 | 72,464 | 947,475 | 588,382 | 0 | 127 |
| 39 | 4 | No | Yes | 56 | 12 | 2,507,052 | 4,207,272 | 92,518 | 1,047,767 | 645,405 | 0 | 124 |
| 40 | 4 | No | Yes | 56 | 6 | 2,452,797 | 3,987,564 | 90,154 | 989,103 | 741,244 | 0 | 127 |
| 41 | 4 | Yes | No | 52 | 12 | 2,194,820 | 3,387,609 | 78,353 | 874,065 | 615,145 | 0 | 126 |
| 42 | 4 | Yes | No | 52 | 6 | 1,968,874 | 3,012,285 | 72,143 | 949,787 | 587,557 | 0 | 126 |
| 43 | 4 | Yes | No | 56 | 12 | 2,492,779 | 4,145,829 | 92,181 | 1,050,654 | 643,878 | 0 | 124 |
| 44 | 4 | Yes | No | 56 | 6 | 2,439,158 | 3,926,275 | 89,826 | 991,987 | 740,003 | 0 | 127 |
| 45 | 4 | Yes | Yes | 52 | 12 | 2,203,023 | 3,439,372 | 78,584 | 874,725 | 613,336 | 0 | 127 |
| 46 | 4 | Yes | Yes | 52 | 6 | 1,974,813 | 3,060,897 | 72,310 | 950,601 | 585,129 | 0 | 128 |
| 47 | 4 | Yes | Yes | 56 | 12 | 2,507,319 | 4,208,095 | 92,533 | 1,047,764 | 645,584 | 0 | 124 |
| 48 | 4 | Yes | Yes | 56 | 6 | 2,453,323 | 3,988,932 | 90,179 | 989,219 | 741,457 | 0 | 127 |

¹ Monthly average per resident at opening prices. The national model cannot verify household access.

## Annual orders in case 47

Only existing household orders open to supplier bids enter these columns. The domestic amount values Iraqi work after supplier imports. New IQD covers all eligible basic and additional deliveries across the country. It excludes the wallet tender, dividends and fleet invoices.

| Year | Household tenders | Local awards | Foreign orders left | Raw FX | Advanced FX | Domestic IQD bn | New IQD bn | Common IQD¹ | Extra IQD¹ | Imports nationwide |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 59,833 | 0 | 59,833 | 0 | 0 | 0 | 132,616 | 207,424 | 0 | 152,792 |
| 2028 | 54,160 | 0 | 54,160 | 0 | 0 | 0 | 154,828 | 207,289 | 0 | 149,887 |
| 2029 | 50,154 | 0 | 50,154 | 0 | 0 | 0 | 175,138 | 203,776 | 0 | 162,412 |
| 2030 | 18,179 | 12,166 | 6,013 | 1,460 | 608 | 13,127 | 186,003 | 208,300 | 344 | 122,120 |
| 2031 | 18,616 | 15,550 | 3,066 | 1,866 | 777 | 16,778 | 188,674 | 210,547 | 2,577 | 99,354 |
| 2032 | 19,732 | 16,430 | 3,302 | 1,972 | 822 | 17,728 | 205,441 | 214,531 | 19,805 | 70,908 |
| 2033 | 18,880 | 15,811 | 3,069 | 1,897 | 791 | 17,060 | 189,705 | 217,146 | 1,985 | 93,275 |
| 2034 | 50,962 | 39,123 | 11,839 | 4,695 | 1,956 | 42,214 | 188,619 | 311,117 | 0 | 73,726 |
| 2035 | 53,308 | 44,314 | 8,994 | 5,318 | 2,216 | 47,815 | 192,103 | 336,665 | 0 | 67,369 |
| 2036 | 52,439 | 44,340 | 8,098 | 5,321 | 2,217 | 47,843 | 194,191 | 317,569 | 0 | 82,816 |
| 2037 | 52,482 | 44,730 | 7,752 | 5,368 | 2,237 | 48,264 | 196,865 | 298,294 | 0 | 113,150 |
| 2038 | 54,232 | 46,444 | 7,788 | 5,573 | 2,322 | 50,113 | 199,937 | 284,943 | 0 | 152,662 |
| 2039 | 58,664 | 50,126 | 8,538 | 6,015 | 2,506 | 54,086 | 255,314 | 298,657 | 51,429 | 171,024 |
| 2040 | 70,571 | 59,408 | 11,164 | 7,129 | 2,970 | 64,101 | 439,239 | 366,117 | 225,860 | 213,446 |
| 2041 | 84,021 | 71,475 | 12,546 | 8,577 | 3,574 | 77,122 | 551,337 | 442,485 | 326,738 | 247,439 |
| 2042 | 99,802 | 85,558 | 14,244 | 10,267 | 4,278 | 92,317 | 708,308 | 532,881 | 466,857 | 295,436 |
| 2043 | 119,044 | 103,458 | 15,586 | 12,415 | 5,173 | 111,631 | 921,756 | 649,765 | 655,256 | 342,751 |
| 2044 | 142,500 | 125,465 | 17,036 | 15,056 | 6,273 | 135,377 | 1,214,466 | 796,298 | 910,902 | 397,447 |
| 2045 | 171,489 | 151,231 | 20,258 | 18,148 | 7,562 | 163,179 | 1,599,405 | 979,857 | 1,244,290 | 459,330 |
| 2046 | 206,591 | 182,710 | 23,881 | 21,925 | 9,136 | 197,144 | 2,055,350 | 1,194,858 | 1,633,582 | 542,922 |
| 2047 | 249,741 | 221,132 | 28,609 | 26,536 | 11,057 | 238,602 | 2,641,394 | 1,456,059 | 2,129,450 | 633,381 |
| 2048 | 300,801 | 266,975 | 33,826 | 32,037 | 13,349 | 288,066 | 3,329,077 | 1,746,003 | 2,702,032 | 726,286 |
| 2049 | 365,267 | 324,071 | 41,196 | 38,889 | 16,204 | 349,673 | 4,200,217 | 2,101,479 | 3,420,670 | 863,313 |
| 2050 | 444,204 | 394,573 | 49,631 | 47,349 | 19,729 | 425,745 | 5,173,853 | 2,507,319 | 4,208,095 | 1,047,764 |

## Fleet production and urban railway service

The fleet is inside the machinery invoice. Domestic value plus finished, raw and advanced imports pays the order. Shifted car orders return to a local queue with import fallback. Rail FX charges urban and shared intercity construction plus rail operations. Subtracting redirected orders from that bill would overstate savings if the new orders need imports.

| Year | Fleet orders | Iraqi awards | Domestic IQD bn | Finished FX | Raw FX | Advanced FX | Cities served | Car orders shifted | Shifted value | Rail FX |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 1,977 | 0 | 0 | 1,977 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2028 | 2,019 | 0 | 0 | 2,019 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2029 | 2,060 | 0 | 0 | 2,060 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2030 | 2,102 | 836 | 902 | 1,266 | 100 | 42 | 0 | 0 | 0 | 0 |
| 2031 | 2,144 | 2,144 | 2,313 | 0 | 257 | 107 | 0 | 0 | 0 | 923 |
| 2032 | 2,185 | 2,185 | 2,358 | 0 | 262 | 109 | 0 | 0 | 0 | 1,383 |
| 2033 | 2,227 | 2,227 | 2,403 | 0 | 267 | 111 | 0 | 0 | 0 | 3,210 |
| 2034 | 2,269 | 2,269 | 2,448 | 0 | 272 | 113 | 0 | 0 | 0 | 3,437 |
| 2035 | 2,310 | 2,310 | 2,493 | 0 | 277 | 116 | 4 | 0 | 0 | 3,233 |
| 2036 | 2,352 | 2,352 | 2,538 | 0 | 282 | 118 | 9 | 10,441 | 163 | 3,674 |
| 2037 | 2,394 | 2,394 | 2,583 | 0 | 287 | 120 | 16 | 29,066 | 454 | 4,263 |
| 2038 | 2,435 | 2,435 | 2,628 | 0 | 292 | 122 | 28 | 34,575 | 540 | 4,193 |
| 2039 | 2,477 | 2,477 | 2,672 | 0 | 297 | 124 | 39 | 35,264 | 551 | 3,629 |
| 2040 | 2,518 | 2,518 | 2,717 | 0 | 302 | 126 | 51 | 35,921 | 561 | 3,604 |
| 2041 | 2,558 | 2,558 | 2,760 | 0 | 307 | 128 | 65 | 36,570 | 571 | 3,218 |
| 2042 | 2,597 | 2,597 | 2,802 | 0 | 312 | 130 | 79 | 37,173 | 581 | 3,005 |
| 2043 | 2,636 | 2,636 | 2,845 | 0 | 316 | 132 | 95 | 37,777 | 590 | 2,759 |
| 2044 | 2,676 | 2,676 | 2,887 | 0 | 321 | 134 | 111 | 38,377 | 600 | 2,557 |
| 2045 | 2,715 | 2,715 | 2,929 | 0 | 326 | 136 | 129 | 38,974 | 609 | 2,391 |
| 2046 | 2,754 | 2,754 | 2,972 | 0 | 330 | 138 | 139 | 39,567 | 618 | 2,262 |
| 2047 | 2,793 | 2,793 | 3,014 | 0 | 335 | 140 | 139 | 40,161 | 627 | 338 |
| 2048 | 2,833 | 2,833 | 3,056 | 0 | 340 | 142 | 139 | 40,752 | 637 | 331 |
| 2049 | 2,872 | 2,872 | 3,099 | 0 | 345 | 144 | 139 | 41,344 | 646 | 353 |
| 2050 | 2,911 | 2,911 | 3,141 | 0 | 349 | 146 | 139 | 41,935 | 655 | 2,075 |

Over 24 years the machinery programme assigns $58,814 million to this fleet, including $51,492 million of Iraqi awards. It buys $7,322 million of finished imports and $8,754 million of foreign inputs for those awards. These are gross costs within the national model.

## Which orders still need imports in 2050?

The five tender channels do not include every national payment abroad. Factory and business orders can themselves be inputs. The residual outside the five channels remains unclassified here.

| Channel | Invoice | Locally supplied | Remaining orders | Raw | Advanced | FX after sourcing | Iraqi IQD bn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Household orders | 444,204 | 394,573 | 49,631 | 47,349 | 19,729 | 116,708 | 425,745 |
| Machinery | 2,356,378 | 1,998,304 | 358,074 | 239,796 | 99,915 | 697,786 | 2,156,170 |
| Service equipment | 10,641 | 10,641 | 0 | 1,277 | 532 | 1,809 | 11,482 |
| Factory inputs | 270,754 | 270,754 | 0 | 32,491 | 13,538 | 46,028 | 292,144 |
| Business inputs | 229,658 | 229,658 | 0 | 27,559 | 11,483 | 39,042 | 247,801 |

Year-end cross-check · $901,373 million across the five channels plus $146,391 million elsewhere. Total national imports are $1,047,764 million.

## Which suppliers have room to grow?

These bids are already in the household and machinery totals. Rows are sorted by unfilled value. Tooling is this year’s spending. The decision describes the following year’s bid and can be affected by the simulation ending.

| Line in 2050 | Request | Award | Unfilled | Tooling | Next bid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Advanced processor fabrication | 149,237 | 0 | 149,237 | 0 | No winning order or service budget |
| Panel assembly and inverters | 91,427 | 0 | 91,427 | 0 | No winning order or service budget |
| Precision machine tools | 126,930 | 73,184 | 53,746 | 32,068 | Competitive with support |
| Electrical drives and cooling | 288,959 | 256,678 | 32,281 | 97,616 | Direct bid |
| Pumps and irrigation controls | 159,426 | 141,989 | 17,437 | 40,382 | Direct bid |
| Food sorting and packing lines | 126,571 | 112,626 | 13,945 | 38,542 | Direct bid |
| Protected vegetables | 10,750 | 733 | 10,017 | 0 | Beyond horizon |
| Cooling and appliance repair | 42,413 | 34,513 | 7,899 | 0 | Beyond horizon |
| Dates and cold storage | 9,162 | 2,716 | 6,446 | 0 | Beyond horizon |
| Locally designed garments | 13,193 | 7,223 | 5,970 | 0 | Beyond horizon |
| Business software and support | 25,897 | 21,040 | 4,857 | 0 | Beyond horizon |
| Pulses and flour | 4,764 | 0 | 4,764 | 0 | No winning order or service budget |
| Insulating glass and interiors | 24,040 | 19,972 | 4,069 | 0 | Beyond horizon |
| Irrigated rice | 3,176 | 0 | 3,176 | 0 | No winning order or service budget |
| Learning media in local languages | 13,193 | 10,761 | 2,432 | 0 | Beyond horizon |
