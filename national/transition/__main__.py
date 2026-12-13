"""Replay a plan with edits or verify one saved design."""

import argparse
import json
from pathlib import Path
from transition.config import FUTURES, LABELS
from transition.pathway import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--future", choices=FUTURES, default="normal")
    parser.add_argument("--policy", choices=LABELS["policies"])
    parser.add_argument("--level", choices=LABELS["levels"])
    parser.add_argument("--research", choices=LABELS["research"])
    parser.add_argument("--change", type=json.loads)
    parser.add_argument("--design")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--year", type=int, choices=range(2027, 2052))
    args = parser.parse_args()
    timing = bool(args.design and args.design.startswith("timing-"))
    if args.design:
        if timing:
            from transition.continuity import designs
        else:
            from transition.campaign import designs

        if (
            any([args.level, args.policy, args.research, args.change is not None])
            or args.design not in designs()
        ):
            parser.error("choose an archived design alone or specify a plan with edits")
        config = designs()[args.design]
    else:
        if args.verify:
            parser.error("supply an archived --design for verification")
        if args.change is not None and not isinstance(args.change, dict):
            parser.error("changes must be an object")
        config = (
            args.level or "near",
            args.policy or "citizen",
            args.research or "learning",
            args.change,
        )
    try:
        result = run(args.future, *config, trace=bool(args.trace))
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    if args.verify:
        if timing:
            from transition.continuity import RESULT, read, summary, reference

            row = summary(
                args.design, args.future, result["annual"], reference(args.future)
            )
        else:
            from transition.campaign import RESULT, read, summary

            row = summary(args.design, args.future, result["annual"])
        if read(RESULT, args.design, args.future) != [row]:
            parser.error("replay differs")
    if args.trace:
        from transition.receipt import source_hash

        result.update(design=args.design, source_sha256=source_hash(), seed=None)
        with args.trace.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, allow_nan=False, indent=1)
            stream.write("\n")
    selected = result["annual"]
    if args.year:
        selected = [selected[args.year - 2027]]
    keys = (
        "year automated_pct paid_h idle_h secure_h low_secure_h carer_secure_h owner_secure_h "
        "low_disposable carer_disposable protection_target_m bridge_paid_m bridge_return_m "
        "bridge_deposit_m bridge_balance_m unrecovered_m orders_paused rollout_pct "
        "essential_pct lost_income_m compensation_m compensation_gap_m dividend_m profit_m "
        "benefit_m cooperative_m cell_ready cell_orders_mwh power_gwh water_mm3 "
        "healthy_ha participants total_debt_m old_arrears_m external_gap_m renewal_m"
    ).split()
    print(
        json.dumps(
            dict(
                future=args.future,
                level=config[0],
                policy=config[1],
                research=config[2],
                changes=config[3] or {},
                verified=args.verify,
                years=[{k: round(a[k], 6) for k in keys} for a in selected],
            ),
            allow_nan=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
