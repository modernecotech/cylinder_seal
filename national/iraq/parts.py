"""Offline readers load local scenario files without a web server."""

import json
import re


def write(folder, key, data):
    if not re.fullmatch("[a-zA-Z0-9_-]+", key):
        raise ValueError("Invalid reader part")
    path = folder / "parts" / (key + ".js")
    path.parent.mkdir(exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    path.write_text(f'loadNationalPart("{key}",{payload})\n', encoding="utf-8")


def read(folder, key):
    content = (folder / "parts" / (key + ".js")).read_text(encoding="utf-8")
    prefix = f'loadNationalPart("{key}",'
    if not content.startswith(prefix) or not content.endswith(")\n"):
        raise ValueError(f"Invalid reader data for {key}")
    return json.loads(content[len(prefix) : -2])


def overview(folder, data):
    by_path = {path: {} for path in data["demography"]}
    for field in ("services", "tasks", "orders", "paths"):
        for key, rows in data.pop(field).items():
            by_path[key.split("/")[0]].setdefault(field, {})[key] = rows
    for path, rows in by_path.items():
        write(folder, "overview-" + path, rows)


def detailed(folder, data):
    """Keep only the cross-scenario and demographic comparisons on the page."""
    columns = """residents_m household_size new_homes_completed_cumulative
        school_buildings_added_cumulative annual_combined_use_per_resident_usd
        remaining_gap domestic_leisure_bn net_exports_bn annual_real_consumption_bn""".split()
    programmes = {}
    for r in data.pop("programmes"):
        programmes.setdefault(r["population_case"] + "/" + r["experiment"], []).append(r)
    data["comparison"] = {}
    for key, series in data.pop("paths").items():
        rows = programmes[key]
        write(folder, "detail-" + key.replace("/", "-"), dict(series=series, programmes=rows))
        results = [[series[0]["annual"].get(k, 0) for k in columns] + [0, 0]]
        for r, row in zip(series[1:], rows, strict=True):
            results.append([*[r["annual"][k] for k in columns], row["guarantee_iqd"], row["covered"]])
        data["comparison"][key] = results
    data["columns"] = columns + ["guarantee_iqd", "covered"]
    return data
