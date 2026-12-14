"""Verify, bundle and restore the reviewed Git tree, including file modes and symlinks."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "archive/2026-12-14"
REVISION = "f4376925d6002bf2d4565d8aedbe00172aaae615"
OUT = ROOT / ".releases"
BUNDLE = OUT / (REVISION + ".tar")
RESTORED = OUT / REVISION
INVENTORY = REVIEW / "Cylinder_Seal_Cleanup_Inventory.csv"


def inventory():
    with INVENTORY.open(encoding="utf-8-sig") as stream:
        rows = {r["path"]: r for r in csv.DictReader(stream)}
    if len(rows) != 992 or any(Path(k).is_absolute() or ".." in Path(k).parts for k in rows):
        raise ValueError("Invalid inventory")
    return rows


def verify(root, rows):
    for path, item in rows.items():
        target = root / path
        content = os.fsencode(os.readlink(target)) if target.is_symlink() else target.read_bytes()
        digest = hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()
        if digest != item["git_blob_sha1"] or len(content) != int(item["bytes"]):
            raise ValueError(f"Changed or missing evidence: {path}")
    print(f"Verified {len(rows)} files at {REVISION}", file=sys.stderr)


def bundle(rows, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(f"Bundle already exists: {destination}")
    tree = subprocess.check_output(["git", "ls-tree", "-rz", REVISION], cwd=ROOT)
    entries = {}
    for record in tree.decode().strip("\0").split("\0"):
        header, path = record.split("\t", 1)
        mode, kind, digest = header.split()
        if kind != "blob" or digest != rows[path]["git_blob_sha1"]:
            raise ValueError(path)
        entries[path] = mode
    if entries.keys() != rows.keys():
        raise ValueError("Tree differs from reviewed inventory")
    subprocess.run(
        ["git", "archive", "--format=tar", "-o", destination, REVISION], cwd=ROOT, check=True
    )
    with tarfile.open(destination) as archive:
        members = {e.name: e for e in archive if not e.isdir()}
        if members.keys() != entries.keys():
            raise ValueError("Incomplete archive")
        for name, e in members.items():
            if e.issym() != (entries[name] == "120000") or (
                e.isfile() and bool(e.mode & 0o111) != (entries[name] == "100755")
            ):
                raise ValueError("Archive mode mismatch: " + name)
    print(destination)


def restore(rows, source, target):
    """Always restore into a new folder. Never overwrite a working copy."""
    target.mkdir(parents=True, exist_ok=False)
    with tarfile.open(source) as archive:
        paths = set()
        for item in archive:
            if item.isdir():
                continue
            if item.name not in rows or item.name in paths or not (item.isfile() or item.issym()):
                raise ValueError(f"Unexpected member {item.name}")
            if item.issym() and rows[item.name]["proposed_action"] != "Preserve symlink":
                raise ValueError("Unexpected symlink")
            paths.add(item.name)
            archive.extract(item, target, filter="data")
    verify(target, rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["bundle", "restore", "verify", "map", "release"])
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    parser.add_argument("--target", type=Path, default=RESTORED)
    args = parser.parse_args()
    rows = inventory()
    if args.action == "bundle":
        bundle(rows, args.bundle.resolve())
    elif args.action == "restore":
        restore(rows, args.bundle, args.target)
    elif args.action == "verify":
        verify(args.target, rows)
    elif args.action == "map":
        from dependencies import scan

        print(json.dumps(scan(ROOT), indent=2, sort_keys=True))
    elif args.action == "release":
        release = {k: v for k, v in rows.items() if v["classification"] == "release"}
        verify(args.target, release)
        files = {
            k: {
                "bytes": int(r["bytes"]),
                "sha256": hashlib.sha256((args.target / k).read_bytes()).hexdigest(),
            }
            for k, r in sorted(release.items())
        }
        print(json.dumps(dict(revision=REVISION, files=files), indent=2))


if __name__ == "__main__":
    main()
