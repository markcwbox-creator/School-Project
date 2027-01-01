"""NOT USED by the present plan. Since 1 January 2027 (AWS budget) no check in Stage 2B leads to a swap: a failure at Mach 0.90 or 1.40 stops the study (step 46).
Kept because gate.py, aero_tables.py and pick_wing.py ask it whether anything was swapped. The answer is no unless config/high_resolution.json exists.

What happens if the low resolution fails a check in Stage 2B? This script turns each failure into a fixed action, so nobody has to improvise.

  python scripts/swap_speed.py             reads results/qualification/checks.csv and prints what must be done. Changes nothing
  python scripts/swap_speed.py --accept    also writes config/high_resolution.json and the extra run list runs/planned/swap_runs.csv
  then on AWS: sh aws/run_stage.sh 2BX     (only if an aspect ratio failed), and after Stage 3: sh aws/run_stage.sh 4H

Rules:
  - A swapped speed is flown at high resolution by BOTH aircraft, at every sweep and angle of Stage 4. aero_tables.py then refuses low-resolution runs at that speed.
    The two resolutions are never mixed at one speed, because a difference between the aircraft could then be a difference between the methods.
  - Mach 0.90 or 1.40 cannot be swapped: every wing is chosen there.
  - A failed lift check alone is not swapped. It needs a written reason (gate.py)."""
import argparse, csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; CFG, RUNS = ROOT / "config/high_resolution.json", ROOT / "runs/planned/swap_runs.csv"
NEAR_SOUND = [0.95, 1.05, 1.10]; NEXT_AR = {1.0: 5, 20.0: 13}                # what stands in for what: the table in Stage 2B


def facts(run_id):
    """Speed, angle and aspect ratio, read from a run's name."""
    p = run_id.split("_"); get = lambda c: next((x[len(c):] for x in p[2:] if x.startswith(c) and x[len(c):].lstrip("+-").replace(".", "", 1).isdigit()), None)
    return float(get("M")), float(get("A")), float(get("AR") or 0)


def decide(rows):
    """rows of checks.csv -> the action. Only drag and gap failures lead to a swap."""
    act = dict(stop=[], speeds=set(), largest_angle=None, aspect_ratios=set(), reason_needed=[])
    for r in rows:
        if r["result"] != "FAIL" or not r["run"].startswith("2B"): continue
        if r.get("group") == "mesh cap": act["stop"].append(f"{r['check']} = {r['value']}, limit {r['limit']}. Use a finer mesh"); continue
        m, a, ar = facts(r["run"]); extra = r["run"].startswith("2BX_"); text = f"{r['run']}: {r['check']} = {r['value']}, limit {r['limit']}"
        if not r["check"].startswith(("drag", "gap")): act["reason_needed" if r["check"].startswith("lift at") else "stop"].append(text)
        elif ar in NEXT_AR and not extra: act["aspect_ratios"].add(ar)
        elif extra: act["stop"].append(text + ". The next aspect ratio failed too")
        elif a > 2: act["largest_angle"] = 2
        elif m in (0.9, 1.4): act["stop"].append(text + ". Every wing is chosen at this speed")
        elif m == 1.05: act["speeds"].update(NEAR_SOUND)
        else: act["speeds"].add(m)
    return act


def settings():
    """The accepted swap. Nothing is swapped unless the file exists."""
    return json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else dict(speeds=[], largest_angle=None, aspect_ratios=[])


def handled(r):
    """Is this failed check covered by the accepted swap? Used by gate.py."""
    s, act = settings(), decide([r])
    return not act["stop"] and not act["reason_needed"] and set(act["speeds"]) <= set(s["speeds"]) and set(act["aspect_ratios"]) <= set(s["aspect_ratios"]) and (act["largest_angle"] is None or s["largest_angle"] == act["largest_angle"])


def allowed_aspect_ratios(low, high):
    """If aspect ratio 1 failed, only 5 and up may win. If 20 failed, only 13 and below."""
    s = settings()["aspect_ratios"]; return max(low, NEXT_AR[1.0]) if 1.0 in s else low, min(high, NEXT_AR[20.0]) if 20.0 in s else high


def extra_runs(plan, act):
    """The run list of the swap, made from rows that are already planned."""
    out = []
    for r in plan:
        if r["stage"] == "4" and float(r["mach"]) in act["speeds"] and not r["note"].startswith("repeat"):
            out.append(dict(r, run_id="4H" + r["run_id"][1:].replace(f"_{r['mesh']}", "_rans_coarse"), stage="4H", first_needed="4H", computer="AWS", solver="RANS", mesh="rans_coarse", cells_millions="", note="swap", copy=""))
        if r["stage"] == "2B" and r["aspect_ratio"] and float(r["aspect_ratio"]) in act["aspect_ratios"]:
            new = NEXT_AR[float(r["aspect_ratio"])]; out.append(dict(r, run_id=r["run_id"].replace("2B_", "2BX_", 1).replace(f"_AR{r['aspect_ratio']}_", f"_AR{new}_"), stage="2BX", first_needed="2BX", aspect_ratio=str(new), copy=""))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--accept", action="store_true"); arg = ap.parse_args(); f = ROOT / "results/qualification/checks.csv"
    if not f.exists(): sys.exit("Stage 2B is not finished: results/qualification/checks.csv is missing")
    act = decide(list(csv.DictReader(open(f, encoding="utf-8")))); plan = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8"))); runs = extra_runs(plan, act)
    for t in act["reason_needed"]: print("NEEDS A WRITTEN REASON:", t)
    if act["stop"]: print("STOP. This cannot be repaired by a swap. Find the cause first:", *act["stop"], sep="\n  "); sys.exit(1)
    if not (act["speeds"] or act["aspect_ratios"] or act["largest_angle"]): print("Nothing to swap."); sys.exit(0)
    if act["speeds"]: print("Fly at high resolution, both aircraft: Mach", ", ".join(f"{m:g}" for m in sorted(act["speeds"])))
    if act["largest_angle"]: print(f"Do not use angles above +{act['largest_angle']} degrees, at any speed")
    for a in sorted(act["aspect_ratios"]): print(f"Aspect ratio {a:g} failed: check aspect ratio {NEXT_AR[a]} (Stage 2BX)")
    print(len(runs), "extra runs:", sum(r["computer"] == "AWS" for r in runs), "AWS,", sum(r["computer"] == "PC" for r in runs), "PC")
    if arg.accept:
        CFG.write_text(json.dumps(dict(_from="scripts/swap_speed.py --accept, from results/qualification/checks.csv. Do not edit by hand.", speeds=sorted(act["speeds"]), largest_angle=act["largest_angle"], aspect_ratios=sorted(act["aspect_ratios"])), indent=2) + "\n", encoding="utf-8")
        if runs:
            with open(RUNS, "w", newline="", encoding="utf-8") as h: w = csv.DictWriter(h, list(plan[0])); w.writeheader(); w.writerows(runs)
        print("saved", CFG.name, "and", RUNS.name)
