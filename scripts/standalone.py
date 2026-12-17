"""Prove a national path works with only maintained inputs, engine and calculator."""

from pathlib import Path
from shutil import copy2, copytree
import json
import subprocess
import sys
import tempfile

national = Path(__file__).resolve().parents[1] / "national"
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    for package in ("iraq", "inputs", "engine"):
        copytree(national/package,root/package)
    for file in ("development/network.json","adaptive/worlds.json","adaptive/plans.json",
                 "adaptive/energy.json","society/activities.csv","society/design.json","society/futures.json"):
        (root/file).parent.mkdir(exist_ok=True)
        copy2(national/file,root/file)
    for module in ("__main__", "model", "industry", "drivers", "continuity", "delivery", "finance",
                   "fiscal", "people"):
        copy2(national/(module+".py"), root)
    for proposal in ("city.csv", "city-tail.csv", "rail.json"):
        (root/"inputs"/proposal).unlink()
    cmd=[sys.executable, "-E", "-s", "-B", ".", "--programme-study", "--plan", "integrated","--future","combined"]
    row=json.loads(subprocess.check_output(cmd,cwd=root))
    if row["year"]!=2051 or row["rail"] or row["population"]<=0:
        raise SystemExit("unexpected independent run")
    print("Standalone Iraq comparison completed through 2051")
    test=json.loads(subprocess.check_output(cmd[:5]+["--purpose"],cwd=root))
    if test["year"]!=25 or not test["orders"]:
        raise SystemExit("missing work and trade comparison")
    life=json.loads(subprocess.check_output(cmd[:5]+["--population","recent"],cwd=root))
    if abs(life["domestic"]["residents_m"]*1e6-life["programme"]["population"])>0.01:
        raise SystemExit("unmatched domestic path")
    print("Standalone demographic and domestic accounts completed through 2050")
    run=json.loads(subprocess.check_output(cmd[:5]+["--economy"],cwd=root))
    if not run["domestic"]["task_saved_h"] or not run["domestic"]["contract_cost_bn"]:
        raise SystemExit("missing automation or service delivery")
    if not run["domestic"]["grid_online_mw"]:
        raise SystemExit("missing commissioned grid")
    copy2(national.parent/"docs/data/transition-terms.json",root/"basket.json")
    sourced = json.loads(subprocess.check_output(
        cmd[:5]+["--economy","--terms","basket.json"],cwd=root))
    if run != sourced or not run["domestic"]["source_machines_bn"]:
        raise SystemExit("default economy differs from Basket first")
    if not life["domestic"]["source_machines_bn"]:
        raise SystemExit("population override disabled domestic procurement")
    replay = json.loads(subprocess.check_output(
        cmd[:5]+["--economy","--terms","iraq/life/transition.json"],cwd=root))
    if round(replay["programme"]["guarantee_iqd"]) != 100000:
        raise SystemExit("fixed-order comparison changed")
    print("Standalone task, power, service and fixed-order accounts completed through 2050")
    worker=json.loads(subprocess.check_output(cmd[:5]+["--handover"],cwd=root))
    if not worker["domestic"]["personal_conversion_bn"] or not worker["domestic"]["worker_payroll_bn"]:
        raise SystemExit("missing worker ledger or FX conversion")
    panel = worker["december_per_resident"]
    if len(panel) != 10 or len({round(r["common_iqd"],6) for r in panel}) != 1:
        raise SystemExit("missing or unequal common order")
    print("Standalone worker transition and resident FX completed through 2050")
