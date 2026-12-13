"""Change a behavioural equation, a single choice or an uncertain coefficient."""

import argparse
import json

from inputs.transition import require
from society.anchors import FUTURES, ROOT, anchor
from society.catalogue import load
from society.economy import RESPONSES, simulate
from society.policy import DESIGN
from society.public import encode, rounded
from society.sampling import SEED


def screening():
    import numpy as np
    from SALib.analyze.morris import analyze
    from SALib.sample.morris import sample

    axes = DESIGN["screening"]
    problem = {
        "num_vars": len(axes),
        "names": list(axes),
        "bounds": list(axes.values()),
    }
    X = sample(problem, 24, seed=SEED)
    book = load()
    rows = []
    effects = []
    for future in ("rapid", "compound"):
        a = anchor(future)
        for profile in ("private", "shared"):
            out = []
            for x in X:
                overrides = {k: float(v) for k, v in zip(axes, x, strict=True)}
                row = simulate(a, profile, overrides, catalogue=book)
                out.append(row)
                rows.append(
                    {
                        "profile": profile,
                        "future": future,
                        "changes": overrides,
                        "secure_h": round(row["secure_h"], 6),
                        "habitat_pct": round(row["habitat_pct"], 6),
                    }
                )
            for key in ("secure_h", "habitat_pct"):
                res = analyze(problem, X, np.array([r[key] for r in out]), seed=SEED)
                for i, name in enumerate(res["names"]):
                    effects.append(
                        dict(
                            profile=profile,
                            future=future,
                            metric=key,
                            variable=name,
                            **{
                                k: round(float(res[k][i]), 6)
                                for k in ("mu", "mu_star", "sigma")
                            },
                        )
                    )
    return {"effects": effects, "rows": rows}


def challenges():
    book = load()
    matched = []
    for f in FUTURES:
        a = anchor(f)
        for profile in DESIGN["profiles"]:
            for response in RESPONSES:
                for price in ("fixed", "scarcity"):
                    r = simulate(
                        a,
                        profile,
                        {"response": response, "price": price},
                        catalogue=book,
                    )
                    matched.append(
                        rounded(
                            {
                                "profile": profile,
                                "future": f,
                                "response": response,
                                "price": price,
                                "secure_h": r["secure_h"],
                                "access_pct": r["essential_pct"],
                                "output": r["output"],
                            }
                        )
                    )
    tests = {
        "private": {},
        "ownership": {"public": 0.45, "worker": 0.4},
        "target": {"week": 29},
        "choice": {"hours_choice": 0.78},
        "care": {"care": 0.56},
        "levy": {"levy": 0.19},
        "restoration": {"green": 0.26},
        "priority": {"allocation": "need"},
        "shared": DESIGN["examples"]["shared"],
        "near_full": {"automation": 1, "access": 1, "rollout": 1},
        "no_tools": {"automation": 0},
        "no_power": {"energy": 0},
        "no_volunteers": {"volunteering": 0},
        "tied": {
            "volunteering": 0,
            "local": 0,
            "grant": 100,
            "portfolio": {"cooling_filters": 0.4, "culture_music": 0.6},
        },
        "independent": {
            "volunteering": 0,
            "local": 0,
            "grant": 100,
            "portfolio": {"cooling_filters": 0.4, "culture_music": 0.6},
            "delivery": "independent",
        },
        "oversized": {"grant": 10000},
    }
    contrasts = {}
    rapid = anchor("rapid")
    for name, opts in tests.items():
        years = simulate(rapid, "private", opts, trace=True, catalogue=book)
        contrasts[name] = {
            "changes": opts,
            "years": [
                rounded(
                    {
                        k: y[k]
                        for k in (
                            "year",
                            "auto_pct",
                            "output",
                            "secure_h",
                            "essential_pct",
                            "habitat_pct",
                            "free_h",
                            "low_cash",
                            "transition_m",
                            "unspent_m",
                            "delivery_gap_m",
                            "service_m",
                            "care_budget_gap_m",
                        )
                    }
                )
                for y in (years[0], years[-1])
            ],
        }
    boundary = []
    for f, changes in [
        ("oil", {"oil": [[2027, 1], [2031, 0.46], [2040, 0.55], [2051, 0.7]]}),
        ("compound", {"oil": 0.48}),
        ("compound", {"oil": 0.57}),
        ("compound", {"oil": 0.62}),
    ]:
        try:
            anchor(f, changes)
        except ValueError as err:
            if "unpayable protected obligations" not in str(err):
                raise
            boundary.append(
                {
                    "future": f,
                    "overrides": changes,
                    "status": "failed",
                    "error": str(err),
                }
            )
        else:
            boundary.append({"future": f, "overrides": changes, "status": "ok"})
    return {"behaviour": matched, "contrasts": contrasts, "boundary": boundary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "sensitivity.json"
    data = encode(screening() | challenges())
    if args.check:
        require(json.loads(path.read_bytes()) == json.loads(data), "screen changed")
    else:
        path.write_bytes(data)


if __name__ == "__main__":
    main()
