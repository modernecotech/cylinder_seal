"""Reconcile the printed examples to the programme, including the worker fund."""


def check_table(source, expected):
    rows = [line for line in source.splitlines() if line.startswith("|")][2:]
    for actual, wanted in zip(rows, expected, strict=True):
        cells = [
            c.strip().replace("−", "-").replace(",", "").strip("$%")
            for c in actual.split("|")[1:-1]
        ]
        if len(cells) != len(wanted):
            raise ValueError(actual)
        for value, field in zip(cells, wanted, strict=True):
            if field is not None:
                places = len(value.partition(".")[2])
                if abs(float(value) - field) > 0.5000001 * 10**-places:
                    raise ValueError(f"Review {actual} near {value}, expected {field}")


def check_publication(study, chapters, results):
    selected = results["fall1/oil-price/80/limited"]
    for key, annual in results.items():
        first = next((r["year"] for r in annual if r["arrears"] > 1e-6), None)
        if first != (None if "/reference/" in key else 2034):
            raise ValueError(f"First arrears changed for {key}")
    dates = [2029, 2030, 2033, 2034, 2035, 2037, 2038, 2039, 2040, 2050]
    indices = ["arrears", "service_unfunded_m", "reserves", "denied_m"]
    check_table(
        study["Which commitment fails first?"],
        [[y, *[selected[y - 2027][k] / 1000 for k in indices]] for y in dates],
    )
    rows = []
    for case, ai in (
        ("reference", 0),
        ("reference", 80),
        ("oil-price", 0),
        ("oil-price", 32),
        ("oil-price", 80),
        ("oil-volume", 80),
    ):
        r = results[f"fall1/{case}/{ai}/limited"][-1]
        rows.append(
            [
                None,
                ai,
                r["employment"] / 1e6,
                r["ai_displaced"],
                r["low_real"],
                100 * r["reliability"],
            ]
        )
    check_table(study["What the employment figures can tell us"], rows)
    rows = []
    for path in ("flat", "departures", "recent", "fall1", "constant", "medium"):
        r = results[f"{path}/oil-price/80/limited"][-1]
        rows.append(
            [
                r["population"] / 1e6,
                r["service_target_m"] / 1000,
                r["service_paid_m"] / 1000,
                r["service_unfunded_m"] / 1000,
                r["employment"] / 1e6,
            ]
        )
    check_table(chapters["Why population changes the decision"], rows)
    r = selected[-1]
    opening = 47.815685097763925
    population = r["population"] / 1e6
    high = results["medium/reference/0/fixed"][-1]["population"] / 1e6
    check_table(
        study["When oil income falls and work changes"],
        [
            [None, opening, 80],
            [None, population, 100 * opening / population],
            [None, population, 80 * opening / population],
            [None, high, 80 * opening / high],
        ],
    )
    indexed = 24 * population / opening
    residual = 141.228 - 24 + indexed - 108.4123 * 0.8
    rows = []
    for growth in [0, 3, 6]:
        other = (124.1852 - 108.4123) * (1 + growth / 100) ** 24
        rows.append(
            [None, other, residual - other, residual - other - indexed * (1 - 0.99**24)]
        )
    check_table(chapters["How large is the revenue problem?"], rows)
    fixed = results["fall1/oil-price/80/fixed"][-1]
    check_table(
        chapters["Can service protection solve the budget problem?"],
        [
            [None, fixed[k] / div, r[k] / div]
            for k, div in (
                ("service_paid_m", 1e3),
                ("service_unfunded_m", 1e3),
                ("low_real", 1),
                ("employment", 1e6),
                ("arrears", 1e3),
                ("denied_m", 1e3),
            )
        ],
    )
    check_agreement(study, chapters)


def check_agreement(study, chapters):
    # Amounts in billions of 2026 dinars. A continuing cohort can receive
    # wages or income protection but never both in the same annual period.
    def ledger(start, saving, jobs, pause=False):
        balance = waiting = 0
        active = 0
        previous = 0
        for year in range(2030, 2040):
            weak = year >= start
            new = 0 if weak and pause else 10_000
            active += int(new > 0)
            hired = previous * (jobs if weak else 60) // 100
            waiting += new - hired
            previous = new
            support = waiting * 6 / 1000
            courses = new * 1.2 / 1000
            cash = active * (saving if weak else 60)
            change = cash - support - courses
            balance += change
            yield [year, waiting, cash, support, courses, change, balance]

    central = list(ledger(2040, 60, 60))
    check_table(
        study["Paying people through the change"],
        [
            [x - 2029, w, c, s, t, d]
            for x, w, c, s, t, d, _ in central
            if x in (2030, 2031, 2032, 2034, 2039)
        ],
    )
    mixed = list(ledger(2034, 30, 20))
    check_table(
        study["What if employers lose orders in 2034?"],
        [[x, w, d, b] for x, w, _, _, _, d, b in mixed[3:]],
    )
    paused = list(ledger(2034, 30, 20, True))
    if paused[-1][1:] != [20000, 120, 120, 0, 0, 168]:
        raise ValueError("Review the alternative to continuing installations")
    earnings = []
    for saving, rate in [(60, 60), (60, 20), (30, 60), (30, 20)]:
        seq = list(ledger(2030, saving, rate))
        _, w, c, s, t, d, _ = seq[-1]
        earnings.append([rate, w, c, s + t, d])
    check_table(
        study["When a transition can pay its way"], [[None, *r] for r in zip(*earnings)]
    )
    weak = list(ledger(2030, 30, 20))
    check_table(
        chapters["A reserve for year eleven"],
        [
            [None, sum(r[k] for r in central), sum(r[k] for r in weak)]
            for k in (2, 3, 4, 5)
        ],
    )
