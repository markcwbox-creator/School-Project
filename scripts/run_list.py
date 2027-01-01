"""The one place that says which runs the study must have. Every script asks here, so no step can quietly work with fewer.

  planned = experiment_matrix.csv + pilot_runs.csv + swap_runs.csv + added_runs.csv, minus removed_runs.csv      (all in runs/planned)

  python scripts/run_list.py remove-mach-0.40 "reason"         step 44: leaves out the Mach 0.40 runs
  python scripts/run_list.py remove-aspect-ratios "reason"     step 44: leaves out aspect ratios 0.5, 1, 16, 18 and 20 at Mach 0.90
  python scripts/run_list.py remove-mach-1.05-check "reason"   step 47: leaves out the last two AWS runs, if the money is gone
  python scripts/run_list.py add-angle RUN_ID "reason"         step 66: one run 2 degrees further than this +4 degree Stage 4 run
  python scripts/run_list.py main-mesh between "reason"        step 28: the backup plan. Every main run moves to the between mesh (or coarse). Refused once a run of Stage 2 or later exists, so the two meshes are never mixed
Nothing else can be removed. Every removal and addition is saved with its reason and must be reported."""
import csv, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; FOLDER = ROOT / "runs/planned"; LISTS = ("experiment_matrix", "pilot_runs", "swap_runs", "added_runs")


def read(name):
    f = FOLDER / f"{name}.csv"; return list(csv.DictReader(open(f, encoding="utf-8"))) if f.exists() else []


def rows(lists=LISTS):
    gone = {r["run_id"] for r in read("removed_runs")}; return [r for n in lists for r in read(n) if r["run_id"] not in gone]


def _save(name, new):
    old = read(name); have = {r["run_id"] for r in old}; new = [r for r in new if r["run_id"] not in have]
    with open(FOLDER / f"{name}.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list((old + new)[0])); w.writeheader(); w.writerows(old + new)
    print(len(new), "runs written to", f"runs/planned/{name}.csv")


if __name__ == "__main__":
    if len(sys.argv) < 3 or not sys.argv[-1].strip(): sys.exit(__doc__)
    what, why = sys.argv[1], sys.argv[-1].strip(); plan = read("experiment_matrix")
    if what == "remove-mach-0.40": _save("removed_runs", [dict(run_id=r["run_id"], reason=why) for r in plan if r["stage"] == "4" and float(r["mach"]) == 0.40])
    elif what == "remove-aspect-ratios": _save("removed_runs", [dict(run_id=r["run_id"], reason=why) for r in plan if r["stage"] == "3T" and float(r["aspect_ratio"]) in (0.5, 1, 16, 18, 20)])
    elif what == "remove-mach-1.05-check": _save("removed_runs", [dict(run_id=r["run_id"], reason=why) for r in plan if r["stage"] == "5" and r["note"] == "last"])
    elif what == "main-mesh" and len(sys.argv) == 4 and sys.argv[2] in ("coarse", "between", "medium"):
        late = [d.name for d in (ROOT / "results/runs").glob("*") if d.name[0] in "2345"]
        if late: sys.exit(f"Refused: {len(late)} runs of Stage 2 or later exist already, for example {late[0]}. The main mesh is chosen before Stage 2")
        f = ROOT / "config/experiment.json"; new, n = re.subn(r'("main_mesh": )"\w+"', rf'\1"{sys.argv[2]}"', (old := f.read_bytes()).decode("utf-8")); assert n == 1; f.write_bytes(new.encode("utf-8"))
        if subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/experiment_matrix.py")]).returncode: f.write_bytes(old); sys.exit("The run list could not be made. Nothing was changed")
        with open(FOLDER / "main_mesh_choice.csv", "a", newline="", encoding="utf-8") as h: csv.writer(h).writerow([sys.argv[2], why])
    elif what == "add-angle" and len(sys.argv) == 4:
        r = next((r for r in rows(("experiment_matrix", "swap_runs")) if r["run_id"] == sys.argv[2]), None)
        if not r or r["stage"] not in ("4", "4H") or float(r["alpha_deg"]) != 4 or float(r["beta_deg"] or 0): sys.exit("give the name of a +4 degree Stage 4 run without sideslip")
        _save("added_runs", [dict(r, run_id=r["run_id"].replace("_A+4_", "_A+6_"), alpha_deg="6", first_needed=r["stage"], copy="", reason=why)])
    else: sys.exit(__doc__)
