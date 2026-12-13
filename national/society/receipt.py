"""Source and batch identity. A result key is (source_sha256, design, future)."""

import argparse
import json
from hashlib import sha256

from inputs.transition import require
from run import digest, inputs
from society.anchors import ROOT
from society.archive import fingerprint, read, validate
from society.sampling import SEED


def hashes():
    code = inputs()
    for source in sorted((ROOT.parent / "engine/social").glob("*.py")):
        code[str(source.relative_to(ROOT.parent))] = digest(source)
    for file in sorted((ROOT.parent / "choices").glob("*.py")):
        code["choices/" + file.name] = digest(file)
    for name in ("design.json", "chain.json"):
        code["choices/" + name] = digest(ROOT.parent / "choices" / name)
    for p in [
        *sorted(ROOT.glob("*.py")),
        *(
            ROOT / k
            for k in (
                "activities.csv",
                "design.json",
                "futures.json",
                "template.html",
                "requirements.txt",
            )
        ),
    ]:
        code["society/" + p.name] = digest(p)
    return {
        "source_sha256": sha256(json.dumps(code, sort_keys=True).encode()).hexdigest(),
        "sources": code,
        "versions": json.loads((ROOT.parent / "inputs/snapshots.json").read_bytes())[
            "revisions"
        ],
        "outputs": {
            k: digest(ROOT / k)
            for k in (
                "designs.json",
                "results.parquet",
                "comparison.csv",
                "sensitivity.json",
                "public.json",
                "two-iraqs.json",
                "index.html",
            )
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "receipt.json"
    data = hashes()
    if args.check:
        saved = json.loads(path.read_bytes())
        require(all(saved[k] == v for k, v in data.items()), "stale society receipt")
        return
    plans = json.loads((ROOT / "designs.json").read_bytes())
    rows = read(ROOT / "results.parquet")
    failures = validate(plans, rows)
    data.update(
        contract="iraq.society/1",
        sampling_seed=SEED,
        run_seed=None,
        policy_count=len(plans),
        cases=len(rows),
        failed=len(failures),
        row_sha256=fingerprint(rows),
    )
    path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
