"""Review local snapshots or explicitly refresh from committed companion files."""

import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
city = "EcoCollect/studies/city-twins-r2"
rail = "OpenSourceRail/cities/Baghdad/metropolitan-network.json"
exporter = "OpenSourceRail/cities/Baghdad/national_reference.py"
shared_rail = city + "/metropolitan/inputs/rail.json"
paths = {
    "stations.json": city + "/data/baghdad-station.json",
    "city-tail.csv": "EcoCollect/national/city-tail.csv",
    "city.csv": city + "/results/baghdad-integrated.csv",
    "weather.json": city + "/data/baghdad-weather.json",
    "technology.json": "EcoCollect/national/technology.json",
    "physical.py": "EcoCollect/national/physical.py",
    "habitat.py": "EcoCollect/national/habitat.py",
    "ensemble.py": "platform-automation/execution_receipts/ensemble.py",
    "workload.json": "OpenSourceDataCentre/data/ai-ready/iraq-workload.json",
    "site.json": "OpenSourceDataCentre/data/country-profiles/iraq-example.json",
    "iraq_workload.py": "OpenSourceDataCentre/scripts/iraq_workload.py",
    "transition.py": "platform-automation/execution_receipts/transition.py",
    "rail.json": rail,
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def committed(src, rev):
    repo, path = src.split("/", 1)
    return subprocess.check_output(["git", "show", rev + ":" + path], cwd=root / repo)


def snapshot(dest, data):
    if dest == "rail.json":
        return subprocess.check_output([sys.executable, "-B", str(root / exporter)])
    if dest != "city.csv":
        return data
    reader = csv.DictReader(io.StringIO(data.decode()))
    output = io.StringIO()
    writer = csv.DictWriter(output, reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(
        r
        for r in reader
        if (r["metropolitan_option"], r["district_option"]) == ("metro_12y", "current")
    )
    return output.getvalue().encode()


def upstream(revisions=None):
    repos = sorted({src.split("/")[0] for src in paths.values()})
    if revisions is None:
        revisions = {
            repo: subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root / repo, text=True
            ).strip()
            for repo in repos
        }
    files = {}
    for src in [
        *paths.values(),
        exporter,
        shared_rail,
        "EcoCollect/national/extend_city.py",
        city + "/metropolitan/results/annual.csv",
    ]:
        data = committed(src, revisions[src.split("/")[0]])
        if data != (root / src).read_bytes():
            raise ValueError("Working source differs from pinned revision: " + src)
        files[src] = data
    if files[rail] != files[shared_rail]:
        raise ValueError("EcoCollect and Rail use different metropolitan cases")
    values = {dest: snapshot(dest, files[src]) for dest, src in paths.items()}
    index = {
        "revisions": revisions,
        "sources": {src: sha(data) for src, data in files.items()},
        "snapshots": {k: {"source": paths[k], "sha256": sha(v)} for k, v in values.items()},
    }
    return index, values


def refresh():
    index, values = upstream()
    for dest, value in values.items():
        (here / "inputs" / dest).write_bytes(value)
    (here / "inputs/snapshots.json").write_text(json.dumps(index, indent=2) + "\n")


def verify(upstream_files=False):
    index = json.loads((here / "inputs/snapshots.json").read_text())
    for dest, src in paths.items():
        record = index["snapshots"][dest]
        if record["source"] != src or sha((here / "inputs" / dest).read_bytes()) != record["sha256"]:
            raise ValueError("Changed snapshot " + dest)
    identity = json.loads((here / "inputs/rail.json").read_bytes())["source_sha256"]
    if identity != index["sources"][rail] or identity != index["sources"][shared_rail]:
        raise ValueError("Wrong network publication")
    if upstream_files and index != upstream(index["revisions"])[0]:
        raise ValueError("Companion revisions do not reproduce snapshots")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    if parser.parse_args().refresh:
        refresh()
    verify(True)
