"""The transition handbook. Generate the tables directly from the national accounts."""

import re
from html import escape

from cases import ELIGIBLE, FUNDING, OIL, PATHS, comparisons
from reconcile import check_publication

POP = {
    "flat": (
        "Unchanged population",
        "The total population stays at its opening level throughout. The age composition can change.",
    ),
    "departures": (
        "Slower growth with departures",
        "Annual births fall 2% and 100,000 more residents leave than arrive each year.",
    ),
    "recent": (
        "Recent decline in births",
        "Birth counts fall about 2.7% annually. Carrying a one-year decline forward is a sensitivity test.",
    ),
    "fall1": (
        "Births decline by 1% a year",
        "Births fall 1% each year. This is the case followed in the annual accounts in this book.",
    ),
    "constant": (
        "Constant annual births",
        "Birth counts remain at their opening level while annual death counts increase.",
    ),
    "medium": (
        "Higher population comparison",
        "The age mix follows the constant births comparison, scaled to the larger total.",
    ),
}
LABELS = {
    "reference": "Reference",
    "oil-price": "Price falls",
    "oil-volume": "Volume falls",
}


def table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(row) + " |"
            for row in [headers, ["---"] + ["---:"] * (len(headers) - 1), *rows]
        ]
    )


def panel(heading, rows, unit, maximum):
    bars = []
    for label, value in rows:
        bars.append(
            f'<div class="series"><span class="label">{escape(label)}</span>'
            f'<div class="track"><div class="bar" style="width:{100 * value / maximum:.4f}%"></div></div>'
            f'<span class="reading">{value:,.1f}</span></div>'
        )
    return f'<figure><figcaption>{heading}</figcaption>{"".join(bars)}<p class="caption">{unit}</p></figure>'


def comparison_chart(runs):
    group = runs["fall1/oil-price/80/limited"]
    dates = [r for r in group if r["year"] in (2027, 2030, 2035, 2040, 2045, 2050)]
    population = [(str(r["year"]), r["population"] / 1e6) for r in dates]
    purchasing = [
        (
            str(r["year"]),
            (100 if r["year"] < 2030 else 80) * 47.815685097763925e6 / r["population"],
        )
        for r in dates
    ]
    return "\n\n".join(
        [
            "What if oil receipts stopped growing and then fell by one fifth in 2030? A ministry that looked only at the national total would miss a continuing decline in the resources available for each resident.",
            panel(
                "How many people share the income?",
                population,
                "Millions of residents, with annual births declining by 1%. The scale runs from zero to 70 million.",
                70,
            ),
            panel(
                "Oil income available per person",
                purchasing,
                "The opening level in 2026 is 100. The scale starts at zero. Hold the lower total receipts constant after the cut.",
                100,
            ),
            "**The decline after 2030 comes entirely from the larger population.** This simple ratio holds everything else still. Changes in costs, revenue collection, ownership and non-oil production could alter what residents can actually use.",
        ]
    )


def labour_table():
    body = []
    for n in range(1, 11):
        found = (n - 1) * 6000
        waiting = n * 10000 - found
        support = waiting * 6 / 1000
        available = 60 * n
        loss = waiting * 6 / 1000 + found * 1.2 / 1000
        body.append(
            [
                str(n),
                f"{found:,}",
                f"{waiting:,}",
                f"{support:.0f}",
                str(available),
                f"{available - support - 12:+.0f}",
                f"{loss:.1f}",
            ]
        )
    return "\n\n".join(
        [
            "Each year 10,000 posts end. From the second year onward, 6,000 people from the previous group take steady work. Everyone else still waiting receives six million dinars a year. New jobs pay 90% of the old wage.",
            table(
                [
                    "Year",
                    "Rehired to date",
                    "Waiting",
                    "Support",
                    "Savings",
                    "Fund balance",
                    "Income lost",
                ],
                body,
            ),
            "The first two counts describe people. The remaining figures are annual billions of dinars at 2026 prices. The annual balance deducts support and 12 billion in training from savings. It excludes financing costs. The last column compares leavers’ earnings and income support with their original wages.",
            "**How to check year ten.** Those waiting lose six million dinars each after support. The people rehired lose 1.2 million each. Multiplying by the two groups gives 276 billion plus 64.8 billion. The employer fund earns a positive balance while the leavers still have less to live on.",
            "If prices also fall, measure how much of that loss the family recovers through lower bills. A saving that goes to all consumers cannot be credited entirely to those leaving work.",
        ]
    )


def annex(runs):
    main = runs["fall1/oil-price/80/limited"]
    for lo in (0, 12):
        window = main[lo : lo + 12]
        span = f"{window[0]['year']}–{window[-1]['year']}"

        def money(r, k):
            return f"{r[k] / 1e3:,.2f}"

        for work in (False, True):
            if work:
                title = "Work and earnings, " + span
                head = [
                    "Year",
                    "Labour force, m",
                    "Employed, m",
                    "AI users",
                    "Work saved",
                    "Displaced",
                    "Real income",
                ]
                rows = [
                    [
                        str(r["year"]),
                        f"{r['workforce'] / 1e6:.2f}",
                        f"{r['employment'] / 1e6:.2f}",
                        f"{r['ai_users']:,.0f}",
                        f"{r['net_time']:,.0f}",
                        f"{r['ai_displaced']:,.0f}",
                        f"\u0024{r['low_real']:,.2f}",
                    ]
                    for r in window
                ]
                explanation = "The first two measures are millions of people. Users are counted in people. Work saved after review and the share displaced are annual full-time equivalents. Real income is annual purchasing power per lower-income resident in constant programme dollars."
                note = "Follow changes in the labour force alongside changes in employment. Population growth affects the number seeking work. Equipment failures, access to electricity and the quality of earlier service also change how many people can use assistance. The columns cannot identify how long an individual remains without a job."
            else:
                title = "Bills and services, " + span
                head = [
                    "Year",
                    "Residents, m",
                    "Due under target",
                    "Paid",
                    "Unpaid bills",
                    "Reserves",
                    "Imports refused",
                ]
                rows = [
                    [
                        str(r["year"]),
                        f"{r['population'] / 1e6:.2f}",
                        *[
                            money(r, k)
                            for k in (
                                "service_target_m",
                                "service_paid_m",
                                "arrears",
                                "reserves",
                                "denied_m",
                            )
                        ],
                    ]
                    for r in window
                ]
                explanation = "Population is in millions. Monetary values are billions of constant programme dollars. The service target is the cost of maintaining the initial payment per resident. The paid column concerns that service alone. Unpaid bills cover outstanding public obligations more broadly."
                note = "Read down the year-end balances for unpaid bills and foreign reserves. Read across each year to compare annual service payments with the target. The value of imports refused concerns orders that could not be financed that year. All figures are rounded separately."
            desc = "Birth counts fall 1% annually. The oil price falls 20% from 2030. Potential AI reach is 80%. Up to 15% of eligible works may be redirected to services."
            yield (
                "Annual accounts",
                title,
                "\n\n".join([desc, table(head, rows), explanation, note]),
                "appendix",
            )
    for path in PATHS:
        for rule in FUNDING:
            short, desc = POP[path]
            fixed = rule == "fixed"
            policy = "Fixed service budget" if fixed else "Service protection"
            body = (
                "The annual service budget is held fixed."
                if fixed
                else "Up to 15% of eligible works can be redirected towards the per-person service target."
            )
            rows = []
            for oil in OIL:
                for ai in ELIGIBLE:
                    r = runs[f"{path}/{oil}/{ai}/{rule}"][-1]
                    rows.append(
                        [
                            LABELS[oil],
                            f"{ai}%",
                            f"{r['employment'] / 1e6:.3f}",
                            f"{r['ai_displaced']:,.0f}",
                            f"\u0024{r['low_real']:.2f}",
                            f"{r['service_unfunded_m'] / 1000:.2f}",
                            f"{r['arrears'] / 1000:.2f}",
                        ]
                    )
            heading = f"{short} · {policy.lower()}"
            lead = f"**{r['population'] / 1e6:.2f} million residents in 2050.** {desc} {body} Both oil reductions are 20% from 2030."
            head = [
                "Oil",
                "AI reach",
                "Jobs, m",
                "Displaced",
                "Real income",
                "Gap",
                "Arrears",
            ]
            units = "Jobs are millions of people employed. Displacement is in full-time equivalents for 2050. Real income is lower-income purchasing power per person that year. The annual service gap and closing arrears are billions. Money is in constant programme dollars."
            base = runs[f"{path}/oil-price/80/{rule}"][-1]
            volume = runs[f"{path}/oil-volume/80/{rule}"][-1]
            footer = f"**Compare the two oil losses.** At 80% potential reach, {100 * base['reliability']:.1f}% of electricity demand is met in the price case and {100 * volume['reliability']:.1f}% in the volume case. Lower production also reduces the assumed availability of fuel for power stations. Fewer active users can reduce reported AI displacement even when service deteriorates."
            yield (
                "Comparisons in 2050",
                heading,
                "\n\n".join([lead, table(head, rows), units, footer]),
                "appendix",
            )


# Selected chapters from Book One are included here to keep both editions self-contained.
PLAN = [
    [
        "The national choices",
        [
            "Which numbers belong together?",
            "The Iraqi starting point",
            "A budget decision in a year of weaker oil income",
            "How large is the revenue problem?",
            "When oil income falls and work changes",
            "chart",
            "Three pressures in the same experiment",
            "Which commitment fails first?",
            "Why population changes the decision",
            "Can service protection solve the budget problem?",
            "What the employment figures can tell us",
            "From an exposed task to a lost livelihood",
        ],
    ],
    [
        "Work and income",
        [
            "A harder test for a million existing jobs",
            "Paying people through the change",
            "work",
            "When a transition can pay its way",
            "What if employers lose orders in 2034?",
            "How much cash has to be ready?",
            "A reserve for year eleven",
            "A household after the last salary",
            "A first job that was never advertised",
            "Beyond the payroll",
            "Where could displaced workers go?",
            "An agreement before the first shift changes",
            "Should the next installation go ahead?",
        ],
    ],
    [
        "Orders and livelihoods",
        [
            "One district, three linked investments",
            "Keeping savings inside Iraq",
            "The Samawah workshop",
            "How a foreign customer becomes a repeat buyer",
            "A foreign customer and a local payroll",
            "Care, teaching and the value of a shorter journey",
            "Six tests of economic independence",
        ],
    ],
    [
        "Bank finance",
        [
            "How a bank would assess a project",
            "Who could finance each stage?",
            "What a delayed invoice does to a solvent firm",
            "Currency risk, guarantees and the cost of waiting",
            "How much is an earlier opening worth?",
            "International participation",
        ],
    ],
    [
        "Capital and ownership",
        [
            "Ownership and the social dividend",
            "Who pays when residents acquire ownership?",
            "A ten-year investment proposal for scrutiny",
            "Where the proposed investment would go",
            "When the money would be needed",
            "What the investment fund could distribute",
            "Public finance and accountability",
        ],
    ],
    [
        "Public services",
        [
            "Following one public dinar",
            "Changing who runs a public service",
            "Payments and public trust",
            "What changes for the bank and the depositor",
            "A neighbourhood study in Samawah",
            "What a municipality could try in ninety days",
            "The district review after ninety days",
            "The first decisions in a sustainable transition",
            "The next two years",
            "What Parliament and residents could ask each year",
            "The test after the oil money is spent",
            "Evidence and limits",
        ],
    ],
]


def contents(title, intro, pages):
    buf = [intro, "", "| Subject | Chapters and pages |", "| --- | --- |"]
    last = ""
    count = 0
    for part, heading, body, style in pages:
        key = re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
        if part == "Comparisons in 2050":
            label = heading.replace(" · fixed service budget", " · fixed").replace(
                " · service protection", " · protected"
            )
        else:
            label = heading
        if part == last and count < 2:
            buf[-1] = buf[-1][:-2] + f" · [{label}](#{key}) |"
            count += 1
        else:
            buf.append(f"| {part if part != last else ''} | [{label}](#{key}) |")
            count = 1
        last = part
    return "Guide to the handbook", title, "\n".join(buf), "toc"


def handbook(study, entries):
    runs = comparisons()
    check_publication(study, entries, runs)
    pages = []
    for category, topics in PLAN:
        for name in topics:
            if name == "chart":
                pages.append(
                    (
                        category,
                        "One fifth less oil income",
                        comparison_chart(runs),
                        "appendix",
                    )
                )
            elif name == "work":
                pages.append(
                    (
                        category,
                        "Where the workers are in each year",
                        labour_table(),
                        "appendix",
                    )
                )
            elif name in entries:
                pages.append((category, name, entries[name], "companion"))
            else:
                body = (
                    study[name]
                    .replace(
                        "The national programme comparison uses",
                        "The separate ownership comparison in the national study uses",
                    )
                    .replace(
                        "The annual programme comparison elsewhere in this study",
                        "A separate ownership comparison in the national study",
                    )
                    .replace("The annual study’s", "The wider national study’s")
                )
                pages.append((category, name, body, ""))
    pages.extend(annex(runs))
    initial = [
        ("Introduction", name, text, "") for name, text in list(entries.items())[:2]
    ]
    assert set(entries) <= {t for _, t, _, _ in initial + pages}
    orders = next(
        i for i, entry in enumerate(pages) if entry[0] == "Orders and livelihoods"
    )
    public = next(i for i, entry in enumerate(pages) if entry[0] == "Public services")
    sections = [
        (
            "Contents",
            "**Work and household income.** Start with the national accounts or follow the employment agreement through ten years. Each chapter heading above the title takes you back to these contents.",
            pages[:orders],
        ),
        (
            "Investment and public decisions",
            "**Where the money comes from.** Follow an order through a bank, an employer and a public budget. The accounts for the longer investment proposal retain the amounts quoted by its authors.",
            pages[orders:public],
        ),
        (
            "Local decisions and evidence",
            "**How to check a decision.** Review a trial, follow the annual accounts and compare all 108 cases. In the final tables each population path appears twice, once for each way of funding services.",
            pages[public:],
        ),
    ]
    nav = "[Work and income](#contents) · [Investment](#investment-and-public-decisions) · [Local decisions and evidence](#local-decisions-and-evidence)\n\n"
    return (
        initial
        + [contents(t, nav + intro, items) for t, intro, items in sections]
        + pages
    )
