"""Federal budget replay (nominal IQD m) and separate payment timing tests (model USD m)."""

import csv
from math import fsum, isclose
from pathlib import Path

from inputs.transition import require

YEARS = (2024, 2025)
SECTORS = ("agriculture", "industry", "transport", "construction_services", "education")
CALENDARS = ("ledger", "2024 paired", "2024 even", "2025 paired", "2025 even")


def records():
    with (Path(__file__).parent / "inputs" / "cbi_budget.csv").open() as file:
        return [{k: int(v) for k, v in row.items()} for row in csv.DictReader(file)]


def replay(rows, anchors):
    """Difference year-to-date flows. The debt column is already an end-month stock."""
    require(
        [(r["year"], r["month"]) for r in rows] == [(y, m) for y in YEARS for m in range(1, 13)],
        "incomplete CBI calendar",
    )
    controls = anchors["cbi25"]
    debt = controls["internal_debt_dec_2023_m_iqd"]
    previous = {}
    history = []
    for row in rows:
        year, month = row["year"], row["month"]
        if month == 1:
            previous = {}
        flow = {
            key.removesuffix("_ytd_m_iqd"): value - previous.get(key, 0)
            for key, value in row.items()
            if key.endswith("_ytd_m_iqd")
        }
        require(flow["revenue"] - flow["expense"] == flow["balance"], "CBI budget imbalance")
        require(flow["current"] + flow["investment"] == flow["expense"], "CBI spending split")
        require(sum(flow[k] for k in SECTORS) == flow["investment"], "CBI investment split")
        require(flow["revenue"] > 0 and flow["investment"] >= 0, "invalid timing weights")
        # Negative differences in individual lines can reflect revisions. Never clip them.
        flow["other_receipts"] = flow["revenue"] - flow["oil_mineral"]
        flow["other_current"] = flow["current"] - sum(
            flow[k] for k in ("compensation", "maintenance", "welfare")
        )
        flow["financing_need"] = -flow["balance"]
        flow["internal_debt_end"] = row["internal_debt_end_m_iqd"]
        flow["internal_debt_change"] = flow["internal_debt_end"] - debt
        flow["unexplained"] = flow["financing_need"] - flow["internal_debt_change"]
        history.append({"year": year, "month": month, **{k + "_m_iqd": v for k, v in flow.items()}})
        debt = flow["internal_debt_end"]
        previous = row
        if (year, month) == (2024, 12):
            require(
                debt == controls["internal_debt_dec_2024_m_iqd"]
                and all(
                    row[k + "_ytd_m_iqd"] == controls[k + "_2024_m_iqd"] for k in ("revenue", "expense")
                ),
                "CBI prior year control",
            )
    return history


def backtest(history, report):
    """Two persistence rules using only 2024 data and a same-family publication comparison."""
    checks = []
    for name in ("revenue", "expense", "financing_need", "investment", "oil_mineral"):
        values = [r[name + "_m_iqd"] for r in history]
        first, second = values[:12], values[12:]
        for rule, estimates in (("flat 2024", [sum(first) / 12] * 12), ("repeat 2024 months", first)):
            errors = [guess - actual for guess, actual in zip(estimates, second, strict=True)]
            checks.append(
                {
                    "line": name,
                    "rule": rule,
                    "year": 2025,
                    "estimate_m_iqd": sum(first),
                    "observed_m_iqd": sum(second),
                    "error_m_iqd": sum(first) - sum(second),
                    "monthly_mae_m_iqd": fsum(map(abs, errors)) / 12,
                }
            )
        if name in ("revenue", "expense"):
            for year, months in zip(YEARS, (first, second)):
                control = round(1000 * report[str(year)][name + "_bn_iqd"])
                checks.append(
                    {
                        "line": name,
                        "rule": "economic report table 18",
                        "year": year,
                        "estimate_m_iqd": control,
                        "observed_m_iqd": sum(months),
                        "error_m_iqd": control - sum(months),
                        "monthly_mae_m_iqd": None,
                    }
                )
    return checks


def calendars(history):
    """Use only the timing of the two observed series, never the currency amounts."""
    weights = {"ledger": [(1 / 12, 1 / 12)] * 12}

    def shares(rows, key):
        values = [r[key + "_m_iqd"] for r in rows]
        total = sum(values)
        require(total > 0, "empty CBI calendar")
        return [x / total for x in values]

    for year in YEARS:
        rows = [r for r in history if r["year"] == year]
        revenue = shares(rows, "revenue")
        weights[f"{year} paired"] = list(zip(revenue, shares(rows, "investment"), strict=True))
        weights[f"{year} even"] = [(r, 1 / 12) for r in revenue]
    require(tuple(weights) == CALENDARS, "unexpected calendars")
    return weights


def near(a, b):
    return isclose(a, b, rel_tol=0, abs_tol=1e-5)


def liquidity(run, investment, opening_cash, weights):
    """Replay each year under fixed borrowing and fixed non-discretionary due dates.

    A positive net position is cash. A negative position is a stock of bills awaiting
    settlement. No extra loan or reserve is posted to close a temporary gap.
    """
    opening_unpaid = 0
    summaries, detail = [], []
    require(len(run["monthly"]) == 12 * len(run["annual"]), "incomplete ledger")
    for i, a in enumerate(run["annual"]):
        ledger = run["monthly"][12 * i : 12 * (i + 1)]
        require(
            all((r["year"], r["month"]) == (a["year"], j) for j, r in enumerate(ledger, 1)),
            "ledger sequence",
        )
        ordinary = investment - a["rail"] - a["ceiling"]
        require(ordinary >= -1e-6, "ordinary investment overcommitted")
        for calendar, shares in weights.items():
            tag = {
                "package": a["package"],
                "scenario": a["scenario"],
                "year": a["year"],
                "calendar": calendar,
            }
            cash, unpaid = opening_cash, opening_unpaid
            monthly = []
            for r, (receipts, capital) in zip(ledger, shares, strict=True):
                revenue = receipts * a["revenue"]
                movable = capital * ordinary
                due = r["obligations_m"] - ordinary / 12 + movable
                funding = r["gross_borrowing_m"] - r["principal_m"]
                position = cash - unpaid + revenue + funding - due
                if near(position, 0):
                    position = 0.0
                new_unpaid = max(0.0, -position)
                increase = max(0.0, new_unpaid - unpaid)
                outside = max(0.0, increase - movable)
                if calendar == "ledger":
                    require(
                        near(r["arrears_m"], new_unpaid)
                        and near(r["contingency_m"], max(position, 0))
                        and near(outside, r["service_gap_m"]),
                        "ledger replay failed",
                    )
                unpaid, cash = new_unpaid, max(position, 0.0)
                monthly.append(
                    dict(
                        **tag,
                        month=r["month"],
                        revenue_m=revenue,
                        ordinary_m=movable,
                        due_m=due,
                        net_funding_m=funding,
                        cash_m=cash,
                        unpaid_m=unpaid,
                        outside_ordinary_m=outside,
                    )
                )
            require(
                near(fsum(r["revenue_m"] for r in monthly), a["revenue"])
                and near(fsum(r["due_m"] for r in monthly), a["existing"])
                and near(fsum(r["ordinary_m"] for r in monthly), ordinary),
                "calendar changed annual amounts",
            )
            require(
                near(cash, ledger[-1]["contingency_m"]) and near(unpaid, a["arrears"]),
                "calendar changed closing accounts",
            )
            peak = max(monthly, key=lambda r: r["unpaid_m"])
            summaries.append(
                dict(
                    **tag,
                    opening_cash_m=opening_cash,
                    opening_unpaid_m=opening_unpaid,
                    lowest_cash_m=min(r["cash_m"] for r in monthly),
                    peak_unpaid_m=peak["unpaid_m"],
                    peak_month=peak["month"] if peak["unpaid_m"] else None,
                    unpaid_months=sum(r["unpaid_m"] > 0 for r in monthly),
                    outside_ordinary_m=fsum(r["outside_ordinary_m"] for r in monthly),
                    closing_cash_m=cash,
                    closing_unpaid_m=unpaid,
                )
            )
            detail.extend(monthly)
        opening_cash, opening_unpaid = ledger[-1]["contingency_m"], ledger[-1]["arrears_m"]
    return summaries, detail
