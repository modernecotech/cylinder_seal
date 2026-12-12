"""Build a self-contained reader for matched national policy experiments."""

import argparse
import csv
import json
from math import isclose, isfinite

from choices import DESIGN, ROOT
from inputs.transition import require

FX = (
    "first_workshop_m",
    "first_imports_m",
    "first_foreign_m",
    "first_project_fx_m",
    "first_held_fx_m",
    "first_national_fx_m",
)
SHADE = (
    "chain_shade_m2",
    "chain_active_m2",
    "chain_job_years",
    "chain_wages_m",
    "chain_sales_m",
    "chain_power_gwh",
    "chain_waste_t",
)
INFRA = (
    "infra_capital_m",
    "infra_grant_m",
    "infra_new_m",
    "infra_paid_m",
    "infra_interest_m",
    "infra_closing_m",
)
PAIRS = {
    "fx_loan": ("fx_owner", FX),
    "fx_release": ("fx_owner", FX),
    "fx_held": ("fx_owner", FX),
    "fx_cap": ("fx_loan", FX),
    "fx_empty": ("fx_release", FX),
    "infra_loan": ("infra_grant", INFRA),
    "infra_mixed": ("infra_grant", INFRA),
    "chain_unfunded": ("chain", SHADE),
    "chain_rejects": ("chain", SHADE),
    "linked_crews": (
        "linked",
        (
            "chain_shade_m2",
            "chain_active_m2",
            "chain_job_years",
            "shop_job_years",
            "public_m",
            "lapsed_m",
        ),
    ),
    "exposure_full": (
        "exposure_none",
        ("public_m", "contracts_m", "peak_arrears_m", "lapsed_m"),
    ),
    "combined_proportional": (
        "coordinated",
        ("lapsed_m", "workshop_lapsed_m", "public_m", "workshop_capital_m"),
    ),
    "proportional": ("public", ("lapsed_m", "public_m", "contracts_m")),
    "own_veto": (
        "own_working",
        ("workshop_capital_m", "shop_job_years", "workshop_lapsed_m"),
    ),
    "currency": (
        "development",
        ("workshop_capital_m", "foreign_interest_m", "closing_unpaid_term_m"),
    ),
}
NATIONAL = ("job_years", "income_2051")


def read(path):
    with path.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    by_id = {r["name"]: r for r in rows}
    require(len(by_id) == len(rows), "duplicate comparison")
    return by_id


def records(directory):
    """Confirm that the two inputs, printed totals and signed differences agree."""
    earlier = read(directory / "results.csv")
    changes = read(directory / "changes.csv")
    experiments = json.loads((ROOT / "tests.json").read_bytes())
    profiles = DESIGN["profiles"]
    cases = {name: (name, {}, "normal", "") for name in profiles}
    for name, profile, edits, condition, against in experiments["experiments"]:
        cases[name] = profile, edits, condition, against

    def policy(name):
        profile, edits, condition, _ = cases[name]
        row = earlier[name]
        require(
            row["profile"] == profile and row["condition"] == condition,
            "comparison does not match experiment",
        )
        return DESIGN["defaults"] | profiles[profile] | edits

    output = []
    for name, (before, fields) in PAIRS.items():
        require(
            changes[name]["against"]
            == earlier[name]["against"]
            == cases[name][3]
            == before,
            "wrong control",
        )
        require(cases[name][2] == cases[before][2], "different shock paths")
        a, b = policy(before), policy(name)
        assumptions = {key: [a[key], b[key]] for key in sorted(a) if a[key] != b[key]}
        require(assumptions, "no changed assumption")
        values = {}
        outcomes = NATIONAL
        if name.startswith("fx_"):
            outcomes += ("closing_unpaid_term_m",)
        if name.startswith("infra_"):
            outcomes += ("lapsed_m", "public_debt_total_m")
        for field in fields + outcomes:
            x, y, delta = (
                float(r[field]) for r in (earlier[before], earlier[name], changes[name])
            )
            require(
                all(isfinite(v) for v in (x, y, delta))
                and isclose(y - x, delta, rel_tol=0, abs_tol=1e-7),
                "incorrect difference in " + field,
            )
            values[field] = [x, y, delta]
        output.append(
            {
                "id": name,
                "control": before,
                "changes": assumptions,
                "measures": values,
                "outcomes": list(outcomes),
                "shock": experiments["conditions"][cases[name][2]],
            }
        )
    return output


def render():
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    require(template.count("@@DATA@@") == 1, "expected one comparison block")
    payload = records(ROOT / "data")
    # Test that every label, assumption, and case has complete language coverage.
    labels = json.loads(
        template.split('id="translations">', 1)[1].split("</script>", 1)[0]
    )
    for row in payload:
        for key in (row["id"], row["id"] + "_note", *row["changes"], *row["measures"]):
            require(key in labels, "missing comparison label " + key)
    for key, text in labels.items():
        require(
            len(text) == 3 and all(isinstance(t, str) and t.strip() for t in text), key
        )
    data = json.dumps(
        payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return template.replace("@@DATA@@", data.replace("<", "\\u003c")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    output = ROOT / "index.html"
    if parser.parse_args().check:
        require(
            output.is_file() and output.read_bytes() == render(),
            "policy comparison page drift",
        )
    else:
        output.write_bytes(render())
