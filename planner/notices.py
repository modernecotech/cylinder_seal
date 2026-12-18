"""Include the platform's crate inventory, licences and notices with binary distributions."""
import json
from pathlib import Path
import subprocess


def output(*args):
    return subprocess.check_output(args, text=True).strip()


host = next(s.split()[1] for s in output("rustc", "-vV").splitlines() if s.startswith("host:"))
metadata = json.loads(output("cargo", "metadata", "--format-version", "1", "--locked",
                             "--offline", "--filter-platform", host))
print("Cylinder Seal   /   Iraq offline national planner")
print("geoBoundaries and Wikimedia Commons, IRQ-ADM1-90741666, CC0 1.0")
print("https://www.geoboundaries.org/api/current/gbOpen/IRQ/ADM1/")
print("\nCargo metadata for", host, "including build and test dependencies\n")
for package in metadata["packages"]:
    root = Path(package["manifest_path"]).parent
    name = package["name"]
    version = package["version"]
    print(name, version, package["license"] or "")
    print(package["repository"] or "", ", ".join(package["authors"]))
    if package["source"]:
        print(f"https://crates.io/crates/{name}/{version}")
        for file in sorted(root.rglob("*")):
            if file.is_file() and file.name.lower().startswith(("copying", "license", "licence", "notice", "copyright", "ofl.")):
                if file.suffix.lower() in {".md", ".txt", "", ".rst", ".html"}:
                    print(file.relative_to(root))
                    print(file.read_text(errors="replace"))
    print("\n" + "-"*72 + "\n")
