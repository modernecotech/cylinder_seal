"""Replay the basket priority comparison, financing grid and supply stresses."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from statistics import fmean

from render_readme import ROOT, table
from iraq.life import care_terms, replay, transition_terms
from iraq.life.settlement import InputShortfall

REFERENCE = "Plan 054"
SELECTED = "Basket first"


def cases():
    yield REFERENCE, care_terms()
    for investment, credit, tradable in product((48, 50, 52, 55), (100, 150, 200), (0, 60, 85, 100)):
        t = transition_terms()
        t["changes"]["invest"] = investment
        p = t["policy"]
        p["industry"]["line_bn"] = credit
        p["import_fallback"] = tradable / 100
        name = SELECTED if t == transition_terms() else f"Budget {investment}-{credit}-{tradable}"
        yield name, t
    for name, changes in (
        ("Priority alone", dict(basket_first=True)),
        ("Priority and payroll", dict(basket_first=True, invoice_payroll=True)),
        ("Priority and same-month oil", dict(basket_first=True, remittance_lag=0)),
        ("All three at original budget", dict(basket_first=True, invoice_payroll=True, remittance_lag=0)),
    ):
        t = care_terms()
        t["policy"].update(changes)
        yield name, t
    for name, changes in (
        ("One-month oil lag", dict(remittance_lag=1, receipt_bridge=False)),
        ("No payroll netting", dict(invoice_payroll=False)),
        ("Zero optional family orders", dict(family_orders=0)),
        ("Withdrawals from 2027", dict(savings_from=2027)),
        ("No extra withdrawals", dict(savings_rate=0)),
        ("Quarter of output ready", dict(ready_share=0.25)),
        ("No ready output", dict(ready_share=0)),
        ("Slower automation", dict(task_profile="extensive")),
        ("Chip disruption", dict(technology_path="chips")),
        ("No volunteer shifts", dict(volunteer_hours=0)),
        ("Few private shifts", dict(take_up_from=2027, take_up=0.2)),
        ("Few private shifts from 2040", dict(take_up_from=2040, take_up=0.2)),
        ("Half of private shifts", dict(take_up_from=2027, take_up=0.5)),
        ("Four fifths of private shifts", dict(take_up_from=2027, take_up=0.8)),
        ("Oil exit in 2035", dict(stop_year=2035)),
    ):
        t = transition_terms()
        t["policy"].update(changes)
        yield name, t
    for name, changes in (("No FX loans", dict(line_bn=0)), ("Four-year build", dict(build_years=4)),
                          ("One-year build", dict(build_years=1))):
        t = transition_terms()
        t["policy"]["industry"].update(changes)
        yield name, t


def evaluate(pair):
    name, terms = pair
    try:
        result = replay(**terms)
    except InputShortfall as error:
        return name, str(error)
    except ValueError as error:
        raise ValueError(f"{name}: {error}") from error
    rows = []
    fields = """basket_short_months wallet_orders_bn wallet_unfilled_bn fallback_orders_bn
        payroll_netted_bn consumer_imports_bn industrial_order_bn investment_bn
        bridge_draw_bn bridge_interest_bn bridge_principal_bn bridge_debt_bn
        minimum_fx_bn closing_fx_bn annual_real_gdp_bn annual_household_use_per_resident_usd
        paid_h_per_adult voluntary_h_per_adult care_need_share hdi_care_target remaining_gap""".split()
    for i, (y, a) in enumerate(zip(result["national"][1:], result["programme_annual"], strict=True)):
        months = result["programme_monthly"][12*i:12*(i+1)]
        rows.append(dict(
            plan=name, year=y["year"], coverage=a["covered"],
            gap_tn=a["guarantee_gap_m"] * 0.0013,
            peak_arrears_tn=max(m["guarantee_arrears_m"] for m in months) * 0.0013,
            peak_retail_index=100 * max(m["next_retail_price"] for m in months),
            unmet_essentials_bn=a["unmet_essentials_m"] / 1000,
            real_basic_iqd=a["real_credit_iqd"], real_extra_iqd=a["real_family_iqd"],
            issue_stock_tn=a["issue_stock_m"] * 0.0013,
            **{k: y[k] for k in fields},
        ))
    return name, rows


def summary(name, terms, rows):
    policy = terms["policy"]
    early = rows[:4]
    end = rows[-1]
    use = "annual_household_use_per_resident_usd"
    return dict(
        plan=name, grid=name == SELECTED or name.startswith("Budget "),
        invest_pct=terms["changes"]["invest"], credit_bn=policy["industry"]["line_bn"],
        fallback_pct=100 * policy.get("import_fallback", 0),
        short_months=sum(r["basket_short_months"] for r in rows),
        peak_arrears_tn=max(r["peak_arrears_tn"] for r in rows),
        unmet_essentials_bn=sum(r["unmet_essentials_bn"] for r in rows),
        early_wallet_bn=sum(r["wallet_orders_bn"] for r in early),
        early_unfilled_bn=sum(r["wallet_unfilled_bn"] for r in early),
        early_fallback_bn=sum(r["fallback_orders_bn"] for r in early),
        early_consumer_imports_bn=sum(r["consumer_imports_bn"] for r in early),
        early_use_usd=fmean(r[use] for r in early),
        early_investment_bn=sum(r["investment_bn"] for r in early),
        peak_retail_index=max(r["peak_retail_index"] for r in rows),
        min_fx_bn=min(r["minimum_fx_bn"] for r in rows),
        draws_bn=sum(r["bridge_draw_bn"] for r in rows),
        interest_bn=sum(r["bridge_interest_bn"] for r in rows),
        repaid_bn=sum(r["bridge_principal_bn"] for r in rows),
        closing_debt_bn=end["bridge_debt_bn"],
        mean_use_usd=fmean(r[use] for r in rows), mean_hdi=fmean(r["hdi_care_target"] for r in rows),
        gdp_bn=end["annual_real_gdp_bn"], use_usd=end[use], hdi=end["hdi_care_target"],
        care_pct_need=100 * end["care_need_share"], paid_h=end["paid_h_per_adult"],
        voluntary_h=end["voluntary_h_per_adult"], missing_homes=end["remaining_gap"],
        issue_stock_tn=end["issue_stock_tn"],
    )


def labour_timing():
    # Keep both the service programme and the basket unchanged. The share
    # applies to conventional private hours before task savings each year.
    for profile, pct in (("near", 20), ("near", 50), ("near", 80), ("extensive", 20)):
        for year in range(2027, 2051):
            t = transition_terms()
            t["policy"].update(take_up_from=year, take_up=pct / 100, task_profile=profile)
            yield (profile, pct, year), t


def timing_result(pair):
    (profile, pct, year), rows = evaluate(pair)
    outcome = dict(automation=profile, private_hours_pct=pct, from_year=year)
    if isinstance(rows, str):
        return outcome | dict(short_months="", min_fx_bn="", gdp_bn="", use_usd="", paid_h="", failure=rows)
    end = rows[-1]
    return outcome | dict(
        short_months=sum(r["basket_short_months"] for r in rows),
        min_fx_bn=min(r["minimum_fx_bn"] for r in rows),
        gdp_bn=end["annual_real_gdp_bn"], use_usd=end["annual_household_use_per_resident_usd"],
        paid_h=end["paid_h_per_adult"], failure="",
    )


def chart(runs):
    """Pair the no-earnings test with actual use, on separate scales."""
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 434" role="img" aria-labelledby="title desc">
<title id="title">Iraq, the first four years of the transition</title>
<desc id="desc">Bars compare basic living costs covered without earnings and total real purchases per resident, including wallet spending. The second measure falls below Plan 054 in 2029 and 2030.</desc>
<style>text{font-family:system-ui,sans-serif;font-size:16px;fill:#16354a}.head{font-size:21px;font-weight:700}.muted{fill:#466172;font-size:15px}.bold{font-weight:650}</style>
<rect width="1040" height="434" fill="#f6f9f8" rx="18"/>
<text x="28" y="41" class="head">Iraq · First four years</text>
<rect x="684" y="26" width="20" height="14" rx="2" fill="#526d93"/>
<text x="714" y="39">Plan 054</text>
<rect x="852" y="26" width="20" height="14" rx="2" fill="#007366"/>
<text x="882" y="39">Basket first</text>
<path d="M28 61H1012 M514 83V397" stroke="#c9d9dd"/>
<text x="28" y="100" class="head">Basic living costs covered</text>
<text x="28" y="126" class="muted">Current entitlement and usable services, without wages</text>
<text x="546" y="100" class="head">Annual purchases per resident</text>
<text x="546" y="126" class="muted">All household purchases, in constant 2024 US dollars</text>''']
    for i in range(4):
        y = 159 + 65*i
        for x in (28, 546):
            parts.append(f'<text x="{x}" y="{y+17}" class="bold">{2027+i}</text>')
        for j, (key, colour) in enumerate(((REFERENCE, "#526d93"), (SELECTED, "#007366"))):
            row = runs[key][i]
            v = row["annual_household_use_per_resident_usd"]
            share = row["coverage"]
            for x, width, label in ((92, 308*share, f"{share:.1%}"), (610, v*310/4500, f"${v:,.0f}")):
                top = y + 24*j - 10
                parts.append(f'<rect x="{x}" y="{top}" width="{width:.2f}" height="16" rx="2" fill="{colour}"/>')
                parts.append(f'<text x="{x+width+9:.2f}" y="{top+14}">{label}</text>')
    return "\n".join(parts + ["</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    inputs = dict(cases())
    schedules = dict(labour_timing())
    with ProcessPoolExecutor(args.jobs) as pool:
        runs = dict(pool.map(evaluate, inputs.items()))
        timing = list(pool.map(timing_result, schedules.items()))
    failed = [dict(plan=name, reason=r) for name, r in runs.items() if isinstance(r, str)]
    complete = {name: rows for name, rows in runs.items() if isinstance(rows, list)}
    if not {REFERENCE, SELECTED} <= complete.keys():
        raise ValueError("Missing transition comparison")
    results = [summary(name, inputs[name], rows) for name, rows in complete.items()]
    files = {
        "diagrams/transition-income.svg": chart(complete),
        "data/transition-hours.csv": table(timing),
        "data/transition-income.csv": table(results),
        "data/transition-income-years.csv": table([r for rows in complete.values() for r in rows]),
        "data/transition-income-infeasible.csv": table(failed) if failed else "plan,reason\n",
        "data/transition-hours-2034.json": json.dumps(schedules["near", 20, 2034], indent=2) + "\n",
        "data/transition-terms.json": json.dumps(inputs[SELECTED], indent=2) + "\n",
    }
    for label, contents in files.items():
        path = ROOT / "docs" / label
        if path.is_file() and path.read_text() == contents:
            continue
        if args.check:
            raise SystemExit(f"Stale comparison in {label}")
        path.write_text(contents)
    print(f"{len(results)} complete, {len(failed)} blocked by funding shortfalls, {len(timing)} timing tests")


if __name__ == "__main__":
    main()
