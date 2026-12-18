"""Assess private, de-identified evidence without exporting the underlying records."""

import argparse
from collections import Counter
import json
from pathlib import Path
from render_readme import ROOT
from iraq.life import default_terms, handover_terms, machine_terms, replay
from iraq.life.trials import TrialBook
from iraq.life.access import local_checks
from iraq.life.fieldwork import books
from iraq.life.settlement import InputShortfall
from iraq.life.trade import register


def examine(initiatives, households, *, handover=False, trials=None):
    factory = machine_terms if trials is not None else handover_terms if handover else default_terms
    trial_book = TrialBook(trials) if trials is not None else None
    rate = json.loads((ROOT / "national/inputs/anchors.json").read_bytes())["imf"]["iqd_per_usd"]
    catalogue, markets = register([]), []
    contracts, evaluations = books(initiatives, catalogue, rate, markets=markets, trials=trial_book)
    result = dict(scenario="Managed handover" if handover else "Basket first", programmes=evaluations)
    if trial_book:
        result.update(
            scenario="Iraqi toolmaking",
            production=trial_book.rows,
            tested_families=sorted(trial_book.groups),
        )
    # Report the pilot evidence even if the order-only national path later
    # stops for lack of FX. Never count offers or audiences as collections.
    result.update(
        markets=markets,
        catalogue_lines=len(catalogue),
        lines_with_offers=len({r["product"] for r in markets}),
        lines_with_orders=len({product for product, _ in contracts}),
        lines_without_orders=sorted(set(catalogue) - {product for product, _ in contracts}),
    )
    if not isinstance(households, list):
        raise ValueError("expected household observations")
    if households:
        checks = local_checks(replay(**factory()), households)
        result.update(
            sample_months=len(checks),
            offers=Counter(x["offer"] for x in checks),
            failed=Counter(k for x in checks for k in x["failed"]),
            missing=Counter(k for x in checks for k in x["unknown"]),
            declined=Counter(k for x in checks for k in x["declined"]),
        )
    result["universal_access"] = "unverified"
    terms = factory()
    terms["policy"]["documented_orders"] = initiatives
    if trial_book:
        terms["policy"]["production_trials"] = trials
    try:
        run = replay(**terms)
    except InputShortfall as exc:
        result["national_stop"] = str(exc)
    else:
        # Keep the new buyer, capacity and pilot references in private run files.
        keys = (
            "year",
            "product",
            "destination",
            "source_channel",
            "unit",
            "delivered_units",
            "uncollected_bn",
            "inputs_bn",
            "fees_bn",
            "net_fx_bn",
            "quote_net_fx_bn",
            "eligible_bn",
            "paid_units",
            "collected_bn",
            "repeat_collected_bn",
            "new_collected_bn",
        )
        result["orders"] = [{k: row[k] for k in keys} for row in run["programme_field_collections"]]
        result["national_2050"] = {
            k: run["national"][-1][k] for k in ("exports_bn", "closing_fx_bn", "care_need_share")
        }
    return result


def reviewed_gateway(data=None):
    """Release only aggregate national indicators, even if the run stops early."""
    from iraq.life.delivery_evidence import terms
    from iraq.life.security import assess

    inputs = terms(data)
    result = dict(scenario="Documented delivery and commissioning", universal_access="unverified")
    try:
        run = replay(**inputs)
    except InputShortfall as exc:
        result.update(national_stop=str(exc), completed=exc.closed_years, finance_and_order_pass=False)
    else:
        result.update(finance_and_order_pass=assess(run)["timing_test_passed"],
                      completed=run["programme_evidence_years"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", nargs="?", const="", metavar="REGISTER",
                        help="Run Open Iraq with reviewed records, empty when no path is given")
    parser.add_argument("--initiatives", type=Path)
    parser.add_argument("--households", type=Path)
    parser.add_argument(
        "--trials", type=Path, help="Use national machine terms with dated production trials"
    )
    parser.add_argument(
        "--handover",
        action="store_true",
        help="Use the national employer fund and dated population path",
    )
    args = parser.parse_args()
    if args.gateway is not None:
        if args.initiatives or args.households or args.handover or args.trials:
            parser.error("Supply one complete gateway register")
        data = json.loads(Path(args.gateway).read_bytes()) if args.gateway else None
        if args.gateway and not isinstance(data, dict):
            parser.error("Expected a gateway JSON object")
        print(json.dumps(reviewed_gateway(data), indent=2))
        raise SystemExit(0)
    print(
        json.dumps(
            examine(
                *[json.loads(p.read_bytes()) if p else [] for p in (args.initiatives, args.households)],
                handover=args.handover,
                trials=json.loads(args.trials.read_bytes()) if args.trials else None,
            ),
            indent=2,
        )
    )
