"""Check maintained local documentation targets without accessing external services."""

from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT=Path(__file__).resolve().parents[1]
files=[*ROOT.glob("*.md"),*ROOT.glob("docs/*.md"),*ROOT.glob("national/*.md"),
       *ROOT.glob("national/*/README.md"),ROOT/"archive/README.md",*ROOT.glob("national/inputs/*.md")]
index = ROOT / "docs/data/README.md"
files.append(index)
index_text = index.read_text()
errors = [
    "Missing table in docs/data/README.md " + str(p.relative_to(ROOT))
    for p in index.parent.rglob("*")
    if p.suffix in {".csv", ".json"} and f"]({p.relative_to(index.parent)})" not in index_text
]
for name in re.findall(r"python3 -B (scripts/[^` ]+\.py)", index_text):
    if not (ROOT / name).is_file():
        errors.append("Missing data generator " + name)
count=0
for path in files:
    body=re.sub(r"```.*?```","",path.read_text(),flags=re.S)
    for raw in re.findall(r"\]\(([^)\n]+)\)",body):
        target=urlsplit(raw.split()[0])
        if not target.scheme and target.path and not target.netloc:
            count+=1
            if not (path.parent/unquote(target.path)).exists():
                errors.append(str(path.relative_to(ROOT))+" → "+raw)
if errors:
    raise SystemExit("\n".join(sorted(set(errors))))
print(f"{count} local links across {len(files)} documents")
