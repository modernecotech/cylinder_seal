"""Check maintained local documentation, section links and published data offline."""

from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def documents():
    # Leave dated archive snapshots and generated build directories untouched.
    for pattern in (
        "*.md",
        "archive/README.md",
        "docs/*.md",
        "docs/*/*.md",
        "national/*.md",
        "national/*/*.md",
        "crates/*/*.md",
        "android/core/*/*.md",
        "ios/*.md",
    ):
        yield from ROOT.glob(pattern)


@lru_cache(maxsize=None)
def sections(path):
    """GitHub-style anchors for the heading forms used in this repository."""
    text = re.sub(r"```.*?```", "", path.read_text(), flags=re.S)
    headings = re.findall(r"^#+ (.+)$", text, re.M)
    headings += re.findall(r"^([^\n]+)\n(?:===+|---+)[ \t]*$", text, re.M)
    anchors = set(re.findall(r'(?:id|name)="([^"]*)"', text))
    for heading in headings:
        label = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading)
        slug = re.sub(r"[^\w -]", "", label.lower().strip()).replace(" ", "-")
        key = slug
        i = 0
        while key in anchors:
            i += 1
            key = f"{slug}-{i}"
        anchors.add(key)
    return anchors


def valid_target(path, url):
    target = (path.parent / unquote(url.path)).resolve() if url.path else path
    if not target.exists():
        return False
    if target.is_dir() and url.fragment:
        target = target / "README.md"
    if target.suffix == ".md" and url.fragment:
        return target.is_file() and unquote(url.fragment) in sections(target)
    return True


def main():
    files = list(documents())
    index = ROOT / "docs/data/README.md"
    index_text = index.read_text()
    errors = [
        "Missing table in docs/data/README.md " + str(p.relative_to(ROOT))
        for p in index.parent.rglob("*")
        if p.suffix in {".csv", ".json"} and f"]({p.relative_to(index.parent)})" not in index_text
    ]
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    generators = set(re.findall(r"python3 -B (scripts/[a-z_]+\.py)", index_text))
    checked = set(
        re.findall(r"^ +(?:- )?(?:run: )?python3 -B (scripts/[a-z_]+\.py) --check\b", workflow, re.M)
    )
    for name in generators:
        if not (ROOT / name).is_file():
            errors.append("Missing data generator " + name)
    for name in generators - checked:
        errors.append("Published generator missing a CI replay: " + name)
    count = 0
    for path in files:
        body = re.sub(r"```.*?```", "", path.read_text(), flags=re.S)
        for raw in re.findall(r"\]\(([^)\n]+)\)", body):
            url = urlsplit(raw.split()[0])
            if url.scheme or url.netloc:
                continue
            count += 1
            if not valid_target(path, url):
                errors.append(f"{path.relative_to(ROOT)} → {raw}")
    if errors:
        raise SystemExit("\n".join(sorted(set(errors))))
    print(f"{count} local links across {len(files)} documents")


if __name__ == "__main__":
    main()
