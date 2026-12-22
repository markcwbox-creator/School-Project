"""Runs SU2 for rows of the run list. Works the same on Windows and on Linux (AWS).

  python scripts/run_case.py RUN_ID [RUN_ID ...]     run these
  python scripts/run_case.py --stage 4               run a whole stage, skipping finished runs
  options: --computer PC or AWS (only that computer's rows)   --threads N (per run)   --jobs J (runs at the same time)   --dry-run   --iter N (short tests only; marks the result TEST_ONLY)

Each run gets results/runs/<RUN_ID>/ holding the exact config, history.csv, SU2's log and summary.json.
A run is CONVERGED only if the stopping rule in docs/12 was met. Anything else is reported, never hidden.
"""
import argparse, csv, hashlib, json, math, os, platform, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from isa import isa

ROOT = Path(__file__).resolve().parent.parent
WIN = os.name == "nt"
SU2 = Path(os.environ.get("SU2_CFD", ROOT / ("tools/SU2-omp/bin/SU2_CFD.exe" if WIN else "/opt/su2/bin/SU2_CFD")))
REF = json.loads((ROOT / "config/reference_values.json").read_text(encoding="utf-8"))
REF["Oblique"] = REF["Baseline"]               # both aircraft always use the same reference values


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def peak_memory_gb(proc):
    """Most memory SU2 used, in GB."""
    if WIN:
        import ctypes
        from ctypes import wintypes as w
        class C(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [(n, ctypes.c_size_t) for n in "peak now a b c d e f".split()]
        c = C(); c.cb = ctypes.sizeof(C)
        ctypes.windll.psapi.GetProcessMemoryInfo(w.HANDLE(int(proc._handle)), ctypes.byref(c), c.cb)
        return c.peak / 1e9
    return proc.usage.ru_maxrss / 1e6


def engine_markers(mach, ref):
    """Engine intake and exhausts (NASA C608 README). The intake pressure is the one that gives NASA's fan-face Mach number, 0.40:
    total pressure behind one straight shock (none below Mach 1), turned into static pressure at Mach 0.40. It is a fixed number, because
    SU2's self-adjusting Mach setting kept the result wobbling by 0.3%.
    NASA gives the exhaust values only at Mach 1.4. Other speeds keep the same engine pressure and temperature ratios,
    relative to the oncoming air's total pressure and temperature (PROPOSED)."""
    if "engine" not in ref: return ""
    e = REF["_engine"]; tr = lambda m: 1 + 0.2 * m * m
    P, T = (tr(mach) / tr(1.4)) ** 3.5, tr(mach) / tr(1.4)
    out = ", ".join(f"{n}, {v['Tt_ratio'] * T * ref['_t']:.3f}, {v['Pt_ratio'] * P * ref['_p']:.2f}, 1.0, 0.0, 0.0" for n, v in e["exhausts"].items())
    shock = 1.0 if mach <= 1 else (1.2 * mach ** 2 / tr(mach)) ** 3.5 * (6 / (7 * mach ** 2 - 1)) ** 2.5          # standard normal-shock relation
    fan = ", ".join(f"{n}, {ref['_p'] * tr(mach) ** 3.5 * shock / tr(v['mach']) ** 3.5:.2f}" for n, v in e["intakes"].items())
    # ENGINE_INFLOW is used instead of OUTLET because SU2's outlet ignores its setting when the air arrives faster than sound
    return f"INLET_TYPE= TOTAL_CONDITIONS\nMARKER_INLET= ( {out} )\nENGINE_INFLOW_TYPE= FAN_FACE_PRESSURE\nMARKER_ENGINE_INFLOW= ( {fan} )"


def air_for(row):
    """Pressure and temperature of the air. Friction depends on them, so wind-tunnel cases use the tunnel's own air."""
    ref, mach = REF[row["aircraft"]], float(row["mach"])
    if ref["air"] == "standard": t, p = isa(REF["_altitude_m"][f"{mach:.2f}"])[:2]; return p, t
    if row["solver"] == "Euler": return ref["air"]["p_Pa"], ref["air"]["T_K"]
    import friction; k = ref["friction_air"]; t = k["total_temperature_K"] / (1 + 0.2 * mach * mach); V = mach * math.sqrt(1.4 * 287.05 * t)
    return k["reynolds_per_m"] * friction.viscosity(t) / V * 287.05 * t, t


def build_meshes(rows, args):
    """Builds every mesh these runs need, once each, before any run starts."""
    import wing_design; from make_mesh import mesh_name, with_winner
    need, skin = {}, {}
    for r in rows:
        if r["mesh"] == "tutorial" or not wing_design.ready(r): continue
        n = mesh_name(with_winner(r))
        if (ROOT / "meshes" / f"{n}.su2").exists(): continue
        if r["solver"] == "RANS":                                   # a friction mesh grows from the Euler mesh of the same shape, which must exist first
            level = "coarse" if r["stage"] == "P" else r["mesh"].split("_", 1)[1] if r["mesh"].startswith("rans_") else json.loads((ROOT / "config/friction_mesh.json").read_text(encoding="utf-8"))["skin_from_mesh"]; base = mesh_name(with_winner(dict(r, mesh=level))); skin[n] = (r["run_id"], level, base)
            if not (ROOT / "meshes" / f"{base}.su2").exists(): need.setdefault(base, (r["run_id"], level))
        else: need.setdefault(n, (r["run_id"], r["mesh"]))
    def make(item):
        name, (rid, level) = item; (ROOT / "meshes").mkdir(exist_ok=True)
        with open(ROOT / "meshes" / f"{name}.log", "w") as log: bad = subprocess.run([sys.executable, str(ROOT / "scripts/make_mesh.py"), "--run", rid, "--mesh", level], stdout=log, stderr=subprocess.STDOUT).returncode
        print("MESH FAILED ITS CHECKS" if bad else "mesh ready", name, flush=True)
    if args.dry_run: print(len(need) + len(skin), "meshes to build:", ", ".join([*need, *skin])); return
    def make_friction(item):
        name, (rid, level, base) = item
        if not (ROOT / "meshes" / f"{base}.su2").exists(): print("MESH SKIPPED", name, "- it needs", base, "first", flush=True); return
        with open(ROOT / "meshes" / f"{name}.log", "w") as log: bad = subprocess.run([sys.executable, str(ROOT / "scripts/make_friction_mesh.py"), "--run", rid, "--skin", level], stdout=log, stderr=subprocess.STDOUT).returncode
        print("MESH FAILED ITS CHECKS" if bad else "mesh ready", name, flush=True)
    with ThreadPoolExecutor(args.mesh_jobs or args.jobs) as pool: list(pool.map(make, need.items())); list(pool.map(make_friction, skin.items()))


def same_run(row, text):
    """A finished run with exactly the same settings and mesh. SU2 has no random part, so its result is copied instead of repeated. Repeats are always flown."""
    if row["note"].startswith("repeat"): return None
    want = hashlib.sha256(text.encode()).hexdigest()
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8")); cfg = f.parent / "run.cfg"
        if s["status"] == "CONVERGED" and s["run_id"] != row["run_id"] and not s["input_row"]["note"].startswith("repeat") and cfg.exists() and hashlib.sha256(cfg.read_text(encoding="utf-8").encode()).hexdigest() == want: return f.parent
    return None


def run(row, args):
    out = ROOT / "results/runs" / row["run_id"]; done = out / "summary.json"
    import wing_design; from make_mesh import mesh_name, with_winner
    if not wing_design.ready(row): print("SKIPPED (Stage 3 has not picked this wing yet):", row["run_id"]); return False
    row = with_winner(row)
    if row["mesh"] == "tutorial":
        ok = (ROOT / "results/benchmark/onera_m6_tutorial/history.csv").exists(); print("SU2's own example is done in Stage 0 (results/benchmark):", "finished" if ok else "NOT DONE"); return ok
    mesh = ROOT / "meshes" / (mesh_name(row) + ".su2")
    if not args.dry_run and not mesh.exists(): print("SKIPPED (its mesh failed the checks):", row["run_id"]); return False
    ref, mach = dict(REF[row["aircraft"]]), float(row["mach"])
    p, t = air_for(row); rans = row["solver"] == "RANS"
    if rans and ref["half"]: ref["half"] = False; ref["area_m2"] *= 2          # friction meshes always hold the whole wing
    ref.update(_p=p, _t=t)
    extra = (["MARKER_SYM= ( SYMMETRY )"] if ref["half"] else []) + [engine_markers(mach, ref)]
    text = (ROOT / f"config/su2_{row['solver'].lower()}_template.cfg").read_text(encoding="utf-8")
    for k, v in dict(MACH=mach, AOA=row["alpha_deg"], BETA=row.get("beta_deg") or 0, P_PA=p, T_K=t, XREF=ref["x"], ZREF=ref["z"], CREF=ref["chord_m"],
                     SREF=ref["area_m2"], WALLS=", ".join(f"{w.strip()}, 0.0" for w in ref.get("walls", "BODY").split(",")) if rans else ref.get("walls", "BODY"), PLOT="BODY, FAN_FACE" if "engine" in ref else "BODY", EXTRA_MARKERS="\n".join(x for x in extra if x), CFL=5.0 if rans else ref.get("cfl", 25.0), CFL_MAX=100.0 if rans else ref.get("cfl_max", "1e10"), CAUCHY=ref.get("cauchy_steps", 100), STOP_ON=ref.get("stop_on", "REL_RMS_DENSITY, LIFT, DRAG"),
                     ITER=args.iter or (20000 if rans else 3000), MESH=os.path.relpath(mesh, out).replace("\\", "/")).items():
        text = text.replace("{" + k + "}", str(v))
    assert not re.search(r"\{[A-Z_]+\}", text), "a blank in the settings file was not filled"
    if done.exists() and not args.iter and json.loads(done.read_text(encoding="utf-8"))["status"] == "CONVERGED" and (out / "run.cfg").exists() and (out / "run.cfg").read_text(encoding="utf-8") == text:      # finished with exactly these settings. An older wing choice or older limits are never reused
        print("already finished:", row["run_id"]); return True
    if args.dry_run: print("would run", row["run_id"]); return True
    if not args.iter and (twin := same_run(row, text)):
        if out.exists(): shutil.rmtree(out)
        shutil.copytree(twin, out); s = json.loads((out / "summary.json").read_text(encoding="utf-8")); s.update(run_id=row["run_id"], input_row=row, copied_from=twin.name)
        (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8"); print("copied", row["run_id"], "from", twin.name, flush=True); return True
    out.mkdir(parents=True, exist_ok=True); (out / "run.cfg").write_text(text, encoding="utf-8")
    start = time.time()
    with open(out / "run.log", "w") as log:
        proc = subprocess.Popen([str(SU2), "-t", str(args.threads), "run.cfg"], cwd=out, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if WIN else 0)      # other programs go first, so the PC stays usable
        if WIN: code = proc.wait()
        else: _, state, proc.usage = os.wait4(proc.pid, 0); code = proc.returncode = os.waitstatus_to_exitcode(state)   # also gives this run's own peak memory
    s = summarise(out, row, code, time.time() - start, peak_memory_gb(proc), mesh, args)
    print(f"{s['status']:14s} {row['run_id']}  CL {s.get('CL')}  CD {s.get('CD')}  {s['minutes']} min  {s['peak_memory_GB']} GB", flush=True)
    return s["status"] == "CONVERGED"


def summarise(out, row, code, seconds, memory, mesh, args):
    log = (out / "run.log").read_text(errors="replace"); hist = out / "history.csv"; last = {}
    if hist.exists():
        rows = list(csv.reader(open(hist))); names = [n.strip().strip('"') for n in rows[0]]
        if len(rows) > 1: last = {n: float(v) for n, v in zip(names, rows[-1])}
    peak = max((float(r[names.index("rms[Rho]")]) for r in rows[1:]), default=0.0) if last else 0.0; fall = peak - last.get("rms[Rho]", peak)
    enough = fall >= (4.0 if row["solver"] == "RANS" else REF[row["aircraft"]].get("density_orders_below_peak", 0.0))        # the C608's own rule; other cases use SU2's 6-orders test
    good = enough and code == 0 and "All convergence criteria satisfied" in log and all(math.isfinite(v) for v in last.values())
    status = "TEST_ONLY" if args.iter else "CONVERGED" if good else "NOT_CONVERGED" if code == 0 else "CRASHED"
    s = dict(run_id=row["run_id"], computer=platform.system(), status=status, exit_code=code, steps=int(last.get("Inner_Iter", -1)) + 1,
             density_error_drop=last.get("relrms[Rho]"), density_error_below_peak=round(fall, 3), CL=last.get("CL"), CD=last.get("CD"), CY=last.get("CSF"),
             C_roll=last.get("CMx"), Cm=last.get("CMy"), C_yaw=last.get("CMz"), minutes=round(seconds / 60, 2),
             threads=args.threads, peak_memory_GB=round(memory, 2), su2_version=(re.search(r"SU2 v(\d+\.\d+\.\d+)", log) or [None, None])[1], python_version=platform.python_version(), mesh=mesh.name, mesh_sha256=sha(mesh),
             config_sha256=sha(out / "run.cfg"), input_row=row)
    (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    if "engine" in REF[row["aircraft"]] and code == 0 and (out / "surface_flow.csv").exists():      # is the engine intake really working?
        from intake_check import fan_face
        s["fan_face"] = fan_face(out); want = REF["_engine"]["intakes"]["FAN_FACE"]["mach"]
        if status == "CONVERGED" and abs(s["fan_face"]["fan_face_mach"] - want) > 0.05: s["status"] = "INTAKE_WRONG"
        if status == "CONVERGED" and row["aircraft"] == "Baseline" and not float(row.get("beta_deg") or 0) and abs(s["CY"]) > 0.01 * max(abs(s["CL"]), 0.02): s["status"] = "NOT_SYMMETRIC"      # a symmetric aircraft in straight air cannot be pushed sideways
        (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    return s


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("ids", nargs="*"); a.add_argument("--stage"); a.add_argument("--threads", type=int, default=8)
    a.add_argument("--jobs", type=int, default=1); a.add_argument("--mesh-jobs", type=int); a.add_argument("--mesh-level", help="only rows with this mesh, e.g. coarse")
    a.add_argument("--computer", choices=("PC", "AWS")); a.add_argument("--dry-run", action="store_true"); a.add_argument("--iter", type=int); args = a.parse_args()
    table = [r for f in ("experiment_matrix", "pilot_runs", "swap_runs") if (ROOT / f"runs/planned/{f}.csv").exists() for r in csv.DictReader(open(ROOT / f"runs/planned/{f}.csv", encoding="utf-8"))]
    pick = [r for r in table if r["run_id"] in args.ids or (args.stage and (r["first_needed"] == args.stage or r["stage"] == args.stage))]
    missing = set(args.ids) - {r["run_id"] for r in pick}
    if missing: sys.exit(f"not in the run list: {sorted(missing)}")
    if args.computer: pick = [r for r in pick if r["computer"] == args.computer]
    if args.mesh_level: pick = [r for r in pick if r["mesh"] == args.mesh_level]
    build_meshes(pick, args)
    with ThreadPoolExecutor(args.jobs) as pool: ok = list(pool.map(lambda r: run(r, args), pick))
    print(f"{sum(ok)} of {len(ok)} finished"); sys.exit(0 if all(ok) else 1)
