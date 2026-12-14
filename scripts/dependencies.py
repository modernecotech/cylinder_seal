"""Conservative study dependencies. Literal references complement Python and receipt edges."""

import ast
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path


def scan(root):
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    paths = {p for p in tracked if p and (root / p).is_file()}
    deps = defaultdict(set)
    names = defaultdict(set)
    for path in paths:
        names[Path(path).name].add(path)
    for path in paths:
        file = root / path
        if file.name == "receipt.json":
            rec = json.loads(file.read_bytes())
            for field in ("sources", "inputs", "outputs"):
                for entry in rec.get(field, {}):
                    if isinstance(entry, str):
                        for target in (
                            "national/" + entry,
                            str(file.parent.relative_to(root) / entry),
                        ):
                            if target in paths:
                                deps[path].add(target)
        if file.suffix not in (".py", ".yml", ".sh", ".md") and file.name != "template.html":
            continue
        source = file.read_text()
        if file.suffix == ".py":
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.ImportFrom):
                    base = Path(path).parent if node.level else Path("national")
                    for _ in range(node.level - 1):
                        base = base.parent
                    modules = [node.module or ""] + [
                        ".".join(filter(None, (node.module, a.name))) for a in node.names
                    ]
                elif isinstance(node, ast.Import):
                    base, modules = Path("national"), [a.name for a in node.names]
                else:
                    continue
                for module in modules:
                    location = base / module.replace(".", "/")
                    for candidate in (str(location) + ".py", str(location / "__init__.py")):
                        if candidate in paths:
                            deps[path].add(candidate)
        # Ambiguous literal file names deliberately include every match.
        for literal in re.findall(
            r"[\w.-]+\.(?:json|csv|html|parquet|pdf|toml|sql|svg|proto|txt|py)\b", source
        ):
            deps[path].update(names[literal])
        if file.suffix in (".yml", ".md"):
            for command in re.findall(r"python3? (?:-B )?-m ([\w.]+)", source):
                module = "national/" + command.removeprefix("national.").replace(".", "/")
                deps[path].update({module + ".py", module + "/__main__.py"} & paths)
        deps[path].discard(path)
    return {k: sorted(v) for k, v in deps.items() if v}


def scope(changed):
    # All shared-code changes retain full replay. Study-only edits can select a family.
    studies = {"atlas", "adaptive", "transition", "society", "coupled"}
    affected = set()
    for name in changed:
        path = Path(name)
        if path.suffix == ".md" or name.startswith("archive/2026-12-14/") or name in (
            ".github/workflows/prototypes.yml","scripts/check_migrations.sh","scripts/check_bindings.sh"
        ):
            continue
        if name.startswith("national/") and len(path.parts) > 2 and path.parts[1] in studies:
            affected.add(path.parts[1])
        elif name.startswith(("national/", "scripts/", ".github/")):
            return "all"
    # Later studies include preceding studies' inputs and implementations.
    order = ["society", "atlas", "coupled", "adaptive", "transition"]
    return ",".join(order[min(map(order.index, affected)) :]) if affected else "docs-or-prototype"


if __name__ == "__main__":
    import sys

    base = sys.argv[1] if len(sys.argv) > 1 else ""
    if not base or not base.strip("0"):
        print("all")
    else:
        result = subprocess.run(
            ["git", "diff", "--name-only", "--no-renames", base, "HEAD"],
            capture_output=True,
            text=True,
        )
        print(scope(result.stdout.splitlines()) if result.returncode == 0 else "all")
