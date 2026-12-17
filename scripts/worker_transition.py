"""Replay the national contract panel and its sensitivities."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from render_readme import ROOT, table
from iraq.life import handover_terms, replay
from iraq.life.handover_report import reader
from iraq.life.security import assess
from iraq.life.settlement import InputShortfall


def cases():
    for label, change in (
        ("Managed handover", {}),
        ("Minimum only", dict(share_basis="minimum")),
        ("Count all deliveries", dict(share_basis="all")),
        ("Gradual installation", dict(task_profile="modest", adoption_months=36)),
        ("Fast installation", dict(adoption_months=1)),
        ("No paid learning uptake", dict(decline_training=True)),
        ("Longer course", dict(training_months=18)),
        ("Lower new wages", dict(transfer_pay=0.7)),
        ("Half taper", dict(taper=0.5)),
        ("Quarter taper", dict(taper=0.25)),
        ("Half buyer pool", dict(orders=50)),
        ("Lower foreign collections", dict(collection=0.85, fx_factor=0.5)),
        ("Chip shortage", dict(technology_path="chips")),
        ("No optional family deliveries", dict(family_orders=0)),
        (
            "Higher local prices",
            dict(
                local=dict(Nineveh=dict(price=1.25, access=1, wait_days=3, agreed_days=7, quality=True))
            ),
        ),
        (
            "Delayed care",
            dict(local=dict(Anbar=dict(price=1, access=1, wait_days=30, agreed_days=7, quality=True))),
        ),
        ("Missed food order", dict(basket_stock={"2035-06": {"Food and eating at home": 0}})),
        ("No new buyers", dict(orders=0)),
    ):
        terms = handover_terms()
        policy = terms["policy"]
        for k, v in change.items():
            target = (
                policy["handover"]
                if k in policy["handover"]
                else terms["changes"]
                if k == "orders"
                else policy
            )
            target[k] = v
        yield label, terms


def period(r):
    return f"{r['year']}-{r['month']:02d}"


def sustained(rows, qualifies):
    """First month of the final continuous successful run, including December 2050."""
    last = max((i for i, r in enumerate(rows) if not qualifies(r)), default=-1)
    return period(rows[last + 1]) if last + 1 < len(rows) else ""


def scenario(pair):
    label, t = pair
    summary = dict(
        case=label,
        stop="",
        short_months=None,
        care_pct=None,
        financial_failures=None,
        support_usd_m=None,
        claims_usd_m=None,
        active_end=None,
        panel_fx_usd_m=None,
        converted_usd_m=None,
        held_usd_m=None,
        closing_reserves_bn=None,
        noncrude_bn=None,
        unpaid_wages_iqd_m=None,
        physical_access="unverified",
    )
    try:
        run = replay(**t)
    except InputShortfall as error:
        return summary | dict(stop=str(error)), [], []
    data = run["programme_resident_provision"]
    months = run["programme_monthly"]
    roles = run["programme_worker_roles"]
    support = run["programme_transition_support"]
    personal = run["programme_personal_fx"]
    results = []
    for c in t["policy"]["handover"]["panel"]:

        def subset(rows):
            return [r for r in rows if r["person"] == c["person"]]

        checks, work, pay, foreign = map(subset, (data, roles, support, personal))
        due = [r for r in pay if r["due_iqd"] > 1e-6]
        results.append(
            dict(
                case=label,
                person=c["person"],
                region=c["region"],
                group=c["group"],
                people=c["people"],
                opening_role=c["role"],
                choice=c["choice"],
                first_notice=next((period(r) for r in work if r["notice_month"]), ""),
                first_change=next((period(r) for r in work if r["first_change"]), ""),
                first_due=period(due[0]) if due else "",
                last_due=period(due[-1]) if due else "",
                due_months=len(due),
                total_support_iqd=fsum(r["paid_iqd"] for r in pay),
                unpaid_support_iqd=pay[-1]["outstanding_iqd"],
                last_due_iqd=pay[-1]["due_iqd"],
                last_earned_iqd=work[-1]["domestic_earned_iqd"],
                last_paid_h=work[-1]["paid_h"],
                last_status=work[-1]["status"],
                last_base_iqd=checks[-1]["base_iqd"],
                last_growth_iqd=checks[-1]["growth_iqd"],
                last_common_iqd=checks[-1]["common_iqd"],
                last_optional_iqd=checks[-1]["optional_iqd"],
                last_distribution_iqd=checks[-1]["distribution_iqd"],
                last_fx_usd=foreign[-1]["closing_usd"],
                minimum_pct=min(r["covered_share"] for r in checks) * 100,
                missed_months=sum(not r["financial_coverage"] for r in checks),
                financial_from=sustained(checks, lambda r: r["financial_coverage"]),
                independent_from=sustained(
                    checks,
                    lambda r: r["financial_coverage"]
                    and r["transition_iqd"] <= 1e-6
                    and pay[(r["year"] - 2027) * 12 + r["month"] - 1]["outstanding_iqd"] <= 1e-6,
                ),
                physical_access="unverified",
            )
        )
    end = run["national"][-1]

    def money(k):
        return fsum(m[k] for m in months)

    count = len(results)
    summary.update(
        short_months=assess(run)["short_months"],
        care_pct=end["care_need_share"] * 100,
        financial_failures=sum(r["missed_months"] for r in results),
        support_usd_m=money("worker_bridge_m"),
        claims_usd_m=months[-1]["worker_claim_m"],
        active_end=sum(r["last_due_iqd"] > 1e-6 for r in results),
        panel_fx_usd_m=fsum(
            (f["foreign_wage_usd"] + f["remittance_usd"]) * f["people"] for f in personal
        )
        / 1e6,
        converted_usd_m=money("personal_conversion_m"),
        held_usd_m=fsum(f["closing_usd"] * f["people"] for f in personal[-count:]) / 1e6,
        closing_reserves_bn=end["closing_fx_bn"],
        noncrude_bn=end["exports_bn"],
        unpaid_wages_iqd_m=fsum(r["unpaid_iqd"] * r["people"] for r in roles[-count:]) / 1e6,
    )
    by_year = []
    if label == "Managed handover":
        for y in run["national"][1:]:
            block = [m for m in months if m["year"] == y["year"]]
            fields = """whole_additional shared_delivery elective_delivery worker_payroll worker_bridge worker_rights personal_conversion process_saving price_pass
            net_gain gain_replacement gain_workers gain_public gain_common gain_dividend_paid gain_unassigned
            private_earnings seller_collected seller_inputs seller_fees seller_shortfall seller_net_fx export_payroll_exchange export_payroll_iqd seller_other_fx
            exports imports foreign_returns net_financing bridge_draw bridge_principal bridge_interest"""
            by_year.append(
                dict(
                    year=y["year"],
                    opening_fx_m=block[0]["opening_fx_m"],
                    closing_fx_m=block[-1]["reserves_m"],
                    worker_claim_m=block[-1]["worker_claim_m"],
                    net_hours_share=block[0]["net_hours_share"],
                    basic_iqd=next(
                        r["base_iqd"] for r in data if r["year"] == y["year"] and r["month"] == 12
                    ),
                    growth_iqd=next(
                        r["growth_iqd"] for r in data if r["year"] == y["year"] and r["month"] == 12
                    ),
                    **{k + "_m": fsum(m[k + "_m"] for m in block) for k in fields.split()},
                )
            )
    return summary, results, by_year


def household_groups(rows):
    """Everyone in the group must pass. The highest income cannot erase a failed order."""
    for name in sorted({r["group"] for r in rows}):
        members = [r for r in rows if r["group"] == name]
        people = sum(r["people"] for r in members)

        def jointly(field):
            dates = [r[field] for r in members]
            return max(dates) if all(dates) else ""

        def mean(field):
            return fsum(r[field] * r["people"] for r in members) / people

        yield dict(
            case=members[0]["case"],
            group=name,
            cohorts=len(members),
            people=people,
            worst_coverage_pct=min(r["minimum_pct"] for r in members),
            failed_person_months=sum(r["people"] * r["missed_months"] for r in members),
            financial_from=jointly("financial_from"),
            independent_from=jointly("independent_from"),
            still_due_people=sum(r["people"] for r in members if r["last_due_iqd"] > 1e-6),
            last_monthly_due_iqd=mean("last_due_iqd"),
            last_unpaid_iqd=mean("unpaid_support_iqd"),
            last_paid_h=mean("last_paid_h"),
            last_earned_iqd=mean("last_earned_iqd"),
            last_common_iqd=mean("last_common_iqd"),
            last_held_usd=mean("last_fx_usd"),
            physical_access="unverified",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(scenario, cases()))
    for stem, rows in (
        ("cases", [r for r, _, _ in results]),
        ("cohorts", [item for _, rows, _ in results for item in rows]),
        ("groups", [item for _, rows, _ in results for item in household_groups(rows)]),
        ("annual", results[0][2]),
    ):
        file = ROOT / "docs/data" / f"iraq-worker-{stem}.csv"
        body = table(rows)
        if args.check:
            if not file.exists() or file.read_text() != body:
                raise SystemExit("Stale worker table " + stem)
        else:
            file.write_text(body)
        print(file.name, len(rows))
    page = ROOT / "docs/iraq-worker-transition.html"
    body = reader(replay(**handover_terms()))
    if args.check:
        if not page.exists() or page.read_text() != body:
            raise SystemExit("Stale worker reader")
    else:
        page.write_text(body)
    print(page.name)


if __name__ == "__main__":
    main()
