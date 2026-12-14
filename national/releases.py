"""Access the frozen studies without depending on generated working-tree files."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess

NATIONAL = Path(__file__).resolve().parent
ROOT = NATIONAL.parent
MANIFEST = json.loads((ROOT / "archive/2026-12-14/release.json").read_bytes())
REVISION = MANIFEST["revision"]
RESTORED = ROOT / ".releases" / REVISION
OUTPUT = NATIONAL / "output"


@lru_cache(maxsize=8)
def artifact(relative):
    name = "national/" + relative
    expected = MANIFEST["files"][name]
    restored = RESTORED / name
    if restored.is_file():
        data = restored.read_bytes()
    else:
        try:
            data = subprocess.check_output(
                ["git", "cat-file", "blob", f"{REVISION}:{name}"], cwd=ROOT,
                stderr=subprocess.PIPE)
        except (FileNotFoundError, subprocess.CalledProcessError) as exc:
            raise FileNotFoundError(
                f"Missing {name}. Restore the reviewed bundle or git fetch origin {REVISION}"
            ) from exc
    if len(data) != expected["bytes"] or sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError("Release checksum mismatch: " + name)
    return data
