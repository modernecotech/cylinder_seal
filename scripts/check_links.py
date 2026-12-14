"""Check maintained local documentation targets without accessing external services."""

from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT=Path(__file__).resolve().parents[1]
files=[*ROOT.glob("*.md"),*ROOT.glob("docs/*.md"),*ROOT.glob("national/*.md"),
       *ROOT.glob("national/*/README.md"),ROOT/"archive/README.md",*ROOT.glob("national/inputs/*.md")]
errors=[]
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
