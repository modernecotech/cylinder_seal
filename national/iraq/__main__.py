"""What can Iraq build, who benefits, and what is left to the next generation?"""

import argparse
import json
from pathlib import Path

from iraq import PLANS, FUTURES, run
from iraq.report import OUTPUT, build, write_csv
from iraq.audit import audit
from iraq import possibilities, life
from engine.opening import RailOrder


def main(args=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="With no arguments build the full offline comparison. Use --plan to inspect one path.",
    )
    parser.add_argument(
        "--purpose",
        action="store_true",
        default=None,
        help="trace a 25-year test of work, trade and claims on output",
    )
    parser.add_argument(
        "--audit", action="store_true", default=None, help="check the last full offline report"
    )
    parser.add_argument("--terms", type=Path, help="JSON parameters for --economy or --purpose")
    parser.add_argument(
        "--economy",
        action="store_true",
        default=None,
        help="run Basket first with Iraqi suppliers, or supply a comparison with --terms",
    )
    parser.add_argument(
        "--protect-basics", action="store_true", default=None,
        help="start with physical provision and Iraqi service equipment or supplied terms, test credit and scheduling, and reject missed baskets or unpaid bills",
    )
    parser.add_argument(
        "--population", choices=(*life.PATHS, "wpp2024", "iraq2050"), help="population and household path for --economy"
    )
    parser.add_argument(
        "--programme-study",
        action="store_true",
        default=None,
        help="run the original independent programme through 2051",
    )
    parser.add_argument("--plan", choices=PLANS)
    parser.add_argument("--future", choices=FUTURES)
    parser.add_argument("--year", type=int, choices=range(2027, 2052), metavar="2027–2051")
    parser.add_argument("--rights", choices=("fixed", "limited", "indexed"))
    parser.add_argument(
        "--ownership",
        type=float,
        help="fraction of programme capital and residual returns held for residents",
    )
    parser.add_argument("--automation", type=float, help="eligible share of tasks from 0 to 1")
    parser.add_argument("--rail", type=int, metavar="START", help="add the optional railway")
    parser.add_argument("--machine-tools", action="store_true", default=None,
                        help="follow machine tools used by the national machinery industries")
    parser.add_argument("--technology-transition", action="store_true", default=None,
                        help="run the national handover with separately paced AI and robotics")
    parser.add_argument("--handover", action="store_true", default=None,
                        help="run the worker-transition and dual-currency case with Basket first")
    parser.add_argument("--out", type=Path, help="new directory for all tables of one path")
    parser.add_argument("--jobs", type=int, default=4, help="workers for full report")
    a = parser.parse_args(args)
    if a.machine_tools or a.technology_transition:
        if a.handover or (a.machine_tools and a.technology_transition):
            parser.error("choose one handover")
        a.handover = True
    if a.handover:
        if a.terms or a.plan or a.protect_basics:
            parser.error("use --handover alone or customise the saved terms with --economy --terms")
        a.economy = True
    if a.protect_basics and not a.economy:
        parser.error("use --protect-basics with --economy")
    if a.audit:
        if any(v is not None for k, v in vars(a).items() if k not in ("audit", "jobs")):
            parser.error("use --audit alone after building the full comparison")
        try:
            print(json.dumps(audit(OUTPUT), indent=2))
        except (ValueError, OSError, KeyError, TypeError, ArithmeticError) as e:
            parser.error(f"Report check failed. {e}")
        return
    if a.jobs < 1:
        parser.error("jobs must be positive")
    if a.out and a.out.exists():
        parser.error("--out must name a new directory")
    single = any(
        getattr(a, key) is not None
        for key in ("plan", "future", "year", "rights", "ownership", "automation", "out")
    )
    if a.purpose and a.programme_study:
        parser.error("choose a single study")
    if a.economy or a.population or (single and not (a.purpose or a.programme_study)):
        if a.programme_study:
            parser.error("choose either the independent study or the integrated economy")
        if a.purpose or a.rail is not None or a.year == 2051:
            parser.error("use --programme-study for 2051 or an independent rail order")
        try:
            # Explicit terms fully specify a replay. Independent plan comparisons
            # keep their own service and income rules, including continuation.
            if a.terms:
                terms = json.loads(a.terms.read_text(encoding="utf-8"))
            else:
                factory = life.equipped_terms if a.protect_basics else life.default_terms
                if a.machine_tools:
                    factory = life.machine_terms
                elif a.handover:
                    factory = life.technology_terms if a.technology_transition else life.handover_terms
                terms = factory() if a.plan in (None, "integrated") else {}
            if not isinstance(terms, dict):
                parser.error("expected a national terms object")
            for key in ("population", "plan", "future", "rights", "ownership", "automation"):
                if getattr(a, key) is not None:
                    terms[key] = getattr(a, key)
            from iraq.life.security import assess, plan

            offers = []
            security = None
            if a.protect_basics:
                terms, result, security, offers = plan(terms)
            else:
                result = life.replay(**terms)
                policy = terms.get("policy") or {}
                if policy.get("feedback") and policy.get("industry") and (policy.get("service_plan") or {}).get("order_fx"):
                    security = assess(result)
        except (OSError, ValueError, TypeError, KeyError) as e:
            parser.error(str(e))
        if a.out:
            a.out.mkdir(parents=True, exist_ok=False)
            for table, rows in result.items():
                if rows:
                    write_csv(a.out / (table + ".csv"), rows)
            if security:
                (a.out / "security.json").write_text(
                    json.dumps(dict(security=security, offers=offers), allow_nan=False, indent=2) + "\n")
            (a.out / "terms.json").write_text(json.dumps(terms, allow_nan=False, indent=2) + "\n")
        i = (a.year or 2050) - 2026
        matched = result["programme_annual"][i - 1]
        transition = {}
        if "programme_worker_roles" in result:
            from .life.handover_report import december

            transition = {"december_iraq": december(result, 2026 + i)}
        print(
            json.dumps(
                {
                    **(dict(security=security, offers=offers) if security else {}),
                    **transition,
                    "domestic": result["national"][i],
                    "prices": [row for row in result["prices"] if row["year"] == 2026 + i],
                    "programme_currency": "Constant 2024 USD million, 1,300 IQD per USD. Per-resident IQD amounts are monthly.",
                    "programme": {k: matched[k] for k in life.PROGRAMME_FIELDS},
                },
                allow_nan=False,
                indent=2,
            )
        )
        if a.protect_basics and not security["settled"]:
            parser.error("plan rejected: unmet basic provision, arrears or outstanding bridge debt")
        return
    if a.rail is not None and not a.programme_study:
        parser.error("use --programme-study for an independent rail order")
    if a.purpose or a.terms:
        if any(
            x is not None
            for x in (a.plan, a.future, a.year, a.rights, a.ownership, a.automation, a.rail)
        ):
            parser.error("use --terms to set assumptions for the physical experiment")
        try:
            terms = json.loads(a.terms.read_text()) if a.terms else {}
            years = possibilities.run(**terms)
        except (OSError, ValueError, TypeError, KeyError) as e:
            parser.error(str(e))
        if a.out:
            a.out.mkdir(parents=True, exist_ok=False)
            possibilities.write_path(a.out, years, terms, write_csv)
        print(json.dumps(years[-1], allow_nan=False, indent=2))
        return
    if not any(v is not None for k, v in vars(a).items() if k != "jobs"):
        return build(a.jobs)
    try:
        result = run(
            a.plan or "integrated",
            a.future or "reference",
            rights=a.rights or "fixed",
            ownership=a.ownership if a.ownership is not None else 0,
            automation=a.automation if a.automation is not None else 0.32,
            rail=RailOrder(start=a.rail) if a.rail is not None else None,
        )
    except ValueError as e:
        parser.error(str(e))
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
        for table, rows in result.items():
            if rows:
                write_csv(a.out / (table + ".csv"), rows)
    print(json.dumps(result["annual"][(a.year or 2051) - 2027], allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
