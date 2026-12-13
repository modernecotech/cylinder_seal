"""Record supplemental inputs against the committed specialist releases."""

import json
import subprocess
from hashlib import sha256
from transition.config import ROOT
from inputs.transition import require

SOURCES = {
    "task_workload.py": "OpenSourceDataCentre/scripts/task_workload.py",
    "materials.py": "EcoCollect/national/materials.py",
    "settlement.py": "platform-automation/execution_receipts/settlement.py",
    "../inputs/rail.json": "OpenSourceRail/cities/Baghdad/metropolitan-network.json",
}


def supplier_path(name):
    if name in ("materials.py", "task_workload.py"):
        return ROOT.parent / "engine/technology" / name
    return ROOT / "pinned" / name


def records():
    output = {}
    for key, source in SOURCES.items():
        repo, name = source.split("/", 1)

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=ROOT.parents[2] / repo)

        sha = git("rev-parse", "HEAD").decode().strip()
        data = git("show", sha + ":" + name)
        if key == "../inputs/rail.json":
            require(
                sha256(data).hexdigest()
                == json.loads((ROOT / key).read_bytes())["source_sha256"],
                "rail source differs",
            )
        else:
            require(
                data == supplier_path(key).read_bytes(), "source changed " + key
            )
        output[key] = dict(source=source, revision=sha, sha256=sha256(data).hexdigest())
    return output


if __name__ == "__main__":
    (ROOT / "pinned.json").write_text(json.dumps(records(), indent=2) + "\n")
