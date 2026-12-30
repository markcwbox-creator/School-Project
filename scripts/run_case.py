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
import identity, run_list
from identity import sha
from isa import isa

ROOT = Path(__file__).resolve().parent.parent
WIN = os.name == "nt"
SU2 = Path(os.environ.get("SU2_CFD", ROOT / ("tools/SU2-omp/bin/SU2_CFD.exe" if WIN else "/opt/su2/bin/SU2_CFD")))
REF = json.loads((ROOT / "config/reference_values.json").read_text(encoding="utf-8"))
REF["Oblique"] = REF["Baseline"]               # both aircraft always use the same reference values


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


def settings(row, mesh_path, iterations=None):
    """Every value written into one run's settings file, the file itself, and the air it flies in. Also used by matrix_tables.py, so the run matrix shows the same numbers."""
    ref, mach = dict(REF[row["aircraft"]]), float(row["mach"])
    p, t = air_for(row); rans = row["solver"] == "RANS"
    if rans and ref["half"]: ref["half"] = False; ref["area_m2"] *= 2          # friction meshes always hold the whole wing
    ref.update(_p=p, _t=t)
    extra = (["MARKER_SYM= ( SYMMETRY )"] if ref["half"] else []) + [engine_markers(mach, ref)]
    text = (ROOT / f"config/su2_{row['solver'].lower()}_template.cfg").read_text(encoding="utf-8")
    values = dict(MACH=mach, AOA=row["alpha_deg"], BETA=row.get("beta_deg") or 0, P_PA=p, T_K=t, XREF=ref["x"], ZREF=ref["z"], CREF=ref["chord_m"],
                     SREF=ref["area_m2"], WALLS=", ".join(f"{w.strip()}, 0.0" for w in ref.get("walls", "BODY").split(",")) if rans else ref.get("walls", "BODY"), PLOT="BODY, FAN_FACE" if "engine" in ref else "BODY", EXTRA_MARKERS="\n".join(x for x in extra if x), CFL=5.0 if rans else ref.get("cfl", 25.0), CFL_MAX=100.0 if rans else ref.get("cfl_max", "1e10"), CFL_ADAPT="YES" if rans else ref.get("cfl_adapt", "YES"), PREC="ILU" if rans else ref.get("preconditioner", "ILU"), MGLEVEL=0 if rans else ref.get("multigrid_levels", 3), CAUCHY=ref.get("cauchy_steps", 100), STOP_ON=ref.get("stop_on", "REL_RMS_DENSITY, LIFT, DRAG"),
                     ITER=iterations or (20000 if rans else 3000), MESH=mesh_path)
    for k, v in values.items(): text = text.replace("{" + k + "}", str(v))
    assert not re.search(r"\{[A-Z_]+\}", text), "a blank in the settings file was not filled"
    return text, values, freestream(row, p, t, ref)


def freestream(row, p, t, ref):
    """The undisturbed air of a run, worked out from its pressure and temperature (R = 287.05 J/kg/K, Sutherland's viscosity). Recorded, not used to steer the run."""
    import friction
    mach = float(row["mach"]); rho = p / (287.05 * t); a = math.sqrt(1.4 * 287.05 * t); V = mach * a; mu = friction.viscosity(t)
    alt = REF["_altitude_m"].get(f"{mach:.2f}") if REF[row["aircraft"]]["air"] == "standard" else None
    return dict(altitude_m=alt, pressure_Pa=round(p, 3), temperature_K=round(t, 4), density_kg_m3=round(rho, 6), speed_of_sound_m_s=round(a, 4), speed_m_s=round(V, 4),
                dynamic_pressure_Pa=round(0.5 * rho * V * V, 3), viscosity_Pa_s=mu, reynolds_per_m=round(rho * V / mu, 1), reynolds_reference_length=round(rho * V / mu * float(ref["chord_m"]), 1),
                total_pressure_Pa=round(p * (1 + 0.2 * mach * mach) ** 3.5, 3), total_temperature_K=round(t * (1 + 0.2 * mach * mach), 4),
                reference_area_m2=ref["area_m2"], reference_length_m=ref["chord_m"], moment_point_m=[ref["x"], 0.0, ref["z"]], half_model=bool(ref["half"]))


def machine():
    """The computer a run used: system, processor, cores and memory. No user or computer names are recorded."""
    info = dict(system=platform.platform(), logical_cores=os.cpu_count(), python=platform.python_version())
    try:
        if WIN:
            import winreg, ctypes
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k: info["processor"] = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
            class M(ctypes.Structure): _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total", "free", "pt", "pf", "vt", "vf", "ve")]
            m = M(); m.len = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); info["memory_GB"] = round(m.total / 1e9, 2)
        else:
            info["processor"] = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), "")
            info["memory_GB"] = round(next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemTotal")) / 1e6, 2)
            kind = Path("/sys/devices/virtual/dmi/id/product_name")
            if kind.exists(): info["machine_type"] = kind.read_text().strip()          # on AWS this is the instance type, e.g. c7i.16xlarge
    except Exception as e: info["details_missing"] = type(e).__name__
    return info


def project_version():
    """Which version of this project's scripts and settings made the run (git commit), and whether any tracked file was changed after it."""
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.rstrip()
    try: return dict(commit=git("rev-parse", "HEAD"), changed_tracked_files=git("status", "--porcelain", "--untracked-files=no").splitlines())
    except OSError: return dict(commit=None)


def wanted_mesh(row, rows=None):
    """Name of the mesh a run needs, and whether the file here is exactly that mesh: same shape, settings, scripts and Gmsh, checks passed, file unchanged (identity.py)."""
    import make_mesh, make_friction_mesh as F; row = make_mesh.with_winner(row); name = make_mesh.mesh_name(row)
    if row["solver"] != "RANS": return name, make_mesh.fingerprint(row)
    skin = dict(row, solver="Euler", mesh=F.skin_level(row)); base = make_mesh.mesh_name(skin)
    if not identity.current(base, make_mesh.fingerprint(skin)): return name, None                    # its skin mesh is missing or outdated, so it is too
    return name, identity.friction_mesh(name, F.thinnest_layer(row, rows if rows is not None else run_list.rows()), identity.report(base)["su2_sha256"])


def flown_elsewhere(name, made):
    """The run that already flew this exact mesh although its file is not here, or None. All angles of one aircraft must use one and the same mesh file, and two computers may not build exactly the same one. So such a mesh is copied, never built a second time."""
    if (ROOT / "meshes" / f"{name}.su2").exists(): return None
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        if s.get("mesh") == f"{name}.su2" and (s.get("mesh_report") or {}).get("made_from") == made and s["status"] not in ("CRASHED", "TEST_ONLY"): return s["run_id"]
    return None


def build_meshes(rows, args):
    """Builds every mesh these runs need, once each, before any run starts. A mesh made from anything else than today's settings is set aside and built again."""
    import wing_design; from make_mesh import fingerprint, mesh_name, with_winner; from make_friction_mesh import skin_level
    need, skin, copy = {}, {}, {}; good = lambda name, made: made is not None and identity.current(name, made)
    for r in rows:
        if r["mesh"] == "tutorial" or not wing_design.ready(r): continue
        n, made = wanted_mesh(r)
        if good(n, made): continue
        if r["solver"] == "RANS":                                   # a friction mesh grows from the Euler mesh of the same shape, which must exist first
            level = skin_level(r); shape = dict(with_winner(r), solver="Euler", mesh=level); base = mesh_name(shape); skin[n] = (r, level, base)
            if not good(base, fingerprint(shape)): need.setdefault(base, (r["run_id"], level))
        elif rid := flown_elsewhere(n, made): copy[n] = rid
        else: need.setdefault(n, (r["run_id"], r["mesh"]))
    for n, rid in copy.items(): print(f"COPY FIRST {n} : copy meshes/{n}.su2 and .json from the computer that flew {rid}. If the file is lost everywhere, build it with make_mesh.py --run {rid}; its runs are then flown again", flush=True)
    if args.no_build and (need or skin): print("NOT BUILT HERE (copy the meshes folder of the PC first):", ", ".join([*need, *skin]), flush=True); return True
    if args.dry_run: print(len(need) + len(skin), "meshes to build:", ", ".join([*need, *skin])); return bool(copy)
    (ROOT / "meshes").mkdir(exist_ok=True)
    def start(name, script, *more):
        identity.set_aside(name)
        with open(ROOT / "meshes" / f"{name}.log", "w") as log: bad = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *more], stdout=log, stderr=subprocess.STDOUT).returncode
        print("MESH FAILED ITS CHECKS" if bad else "mesh ready", name, flush=True)
    def make(item): name, (rid, level) = item; start(name, "make_mesh.py", "--run", rid, "--mesh", level)
    def make_friction(item):
        name, (r, level, base) = item
        if wanted_mesh(r)[1] is None: print("MESH SKIPPED", name, "- it needs", base, "first", flush=True); return
        start(name, "make_friction_mesh.py", "--run", r["run_id"], "--skin", level)
    with ThreadPoolExecutor(args.mesh_jobs or args.jobs) as pool: list(pool.map(make, need.items())); list(pool.map(make_friction, skin.items()))
    return bool(copy)


def same_run(row, text, mesh_sha):
    """A finished run with exactly the same settings and the same mesh contents. SU2 has no random part, so its result is copied instead of repeated. Repeats are always flown."""
    if row["note"].startswith("repeat"): return None
    want = hashlib.sha256(text.encode()).hexdigest()
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8")); cfg = f.parent / "run.cfg"
        if s["status"] == "CONVERGED" and s.get("mesh_sha256") == mesh_sha and s["run_id"] != row["run_id"] and not s["input_row"]["note"].startswith("repeat") and cfg.exists() and hashlib.sha256(cfg.read_text(encoding="utf-8").encode()).hexdigest() == want: return f.parent
    return None


def run(row, args):
    out = ROOT / "results/runs" / row["run_id"]; done = out / "summary.json"
    import wing_design; from make_mesh import mesh_name, with_winner
    if not wing_design.ready(row): print("SKIPPED (Stage 3 has not picked this wing yet):", row["run_id"]); return False
    row = with_winner(row)
    if row["mesh"] == "tutorial":
        ok = (ROOT / "results/benchmark/onera_m6_tutorial/history.csv").exists(); print("SU2's own example is done in Stage 0 (results/benchmark):", "finished" if ok else "NOT DONE"); return ok
    mesh = ROOT / "meshes" / (mesh_name(row) + ".su2")
    if not args.dry_run:
        name, made = wanted_mesh(row)
        if made is None or not identity.current(name, made): print("SKIPPED (no mesh that passed its checks with today's settings):", row["run_id"]); return False
    mesh_sha = sha(mesh) if mesh.exists() else None
    text, values, air = settings(row, os.path.relpath(mesh, out).replace("\\", "/"), args.iter)
    old = json.loads(done.read_text(encoding="utf-8")) if done.exists() else {}
    if old and not args.iter and old["status"] == "CONVERGED" and mesh_sha and old.get("mesh_sha256") == mesh_sha and (out / "run.cfg").exists() and (out / "run.cfg").read_text(encoding="utf-8") == text:      # finished with exactly these settings on exactly this mesh. An older wing choice, older limits or an older mesh are never reused
        print("already finished:", row["run_id"]); return True
    if args.dry_run: print("would run", row["run_id"]); return True
    if not args.iter and (twin := same_run(row, text, mesh_sha)):
        if out.exists(): shutil.rmtree(out)
        shutil.copytree(twin, out); s = json.loads((out / "summary.json").read_text(encoding="utf-8")); s.update(run_id=row["run_id"], input_row=row, copied_from=twin.name)
        (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8"); print("copied", row["run_id"], "from", twin.name, flush=True); return True
    if out.exists(): shutil.rmtree(out)                                      # leftovers of a stopped or outdated run may never be mistaken for this one's
    out.mkdir(parents=True, exist_ok=True); (out / "run.cfg").write_text(text, encoding="utf-8")
    start = time.time(); began = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(out / "run.log", "w") as log:
        proc = subprocess.Popen([str(SU2), "-t", str(args.threads), "run.cfg"], cwd=out, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if WIN else 0)      # other programs go first, so the PC stays usable
        if WIN: code = proc.wait()
        else: _, state, proc.usage = os.wait4(proc.pid, 0); code = proc.returncode = os.waitstatus_to_exitcode(state)   # also gives this run's own peak memory
    s = summarise(out, row, code, time.time() - start, peak_memory_gb(proc), mesh, args, dict(started_utc=began, finished_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), settings={k: v for k, v in values.items() if k not in ("MESH", "EXTRA_MARKERS")}, freestream=air))
    print(f"{s['status']:14s} {row['run_id']}  CL {s.get('CL')}  CD {s.get('CD')}  {s['minutes']} min  {s['peak_memory_GB']} GB", flush=True)
    return s["status"] == "CONVERGED"


def memory_table(pick):
    """Memory that SU2 will need for each mesh, from measured use: without friction 1.2 GB per million cells on the C608 (lighter memory option; highest measured: 1.13, 28 December) and 2.4 on the wind-tunnel wings (highest measured with ILU: 2.34), 7.4 GB per million points with a boundary layer (ONERA test)."""
    import wing_design; from make_mesh import mesh_name, with_winner; seen = {}
    for r in pick:
        if r["mesh"] == "tutorial" or not wing_design.ready(r) or (name := mesh_name(with_winner(r))) in seen: continue
        m = identity.report(name) or {}
        if m.get("cells"): seen[name] = 7.4 * m["points"] / 1e6 if r["solver"] == "RANS" and m.get("points") else (1.2 if r["aircraft"] in ("Baseline", "Oblique") else 2.4) * m["cells"] / 1e6; print(f"{name}: {m['cells']:,} cells, about {seen[name]:.0f} GB")
        else: print(f"{name}: no finished mesh")
    if seen: print(f"The largest needs about {max(seen.values()):.0f} GB. Use a computer with at least {1.25 * max(seen.values()):.0f} GB (a quarter more).")


def averages(steps, names, rule):
    """D25: average forces of a run that swings around a steady value. Compares two averaging lengths and three overlapping halves of the window, as Duensing et al. (2022) did."""
    n = rule["average_steps"]
    if len(steps) < max(n, rule["steps_needed"]): return None
    out = {}
    for q in ("CL", "CD", "CSF", "CMx", "CMy", "CMz"):
        v = [float(r[names.index(q)]) for r in steps[-n:]]; mean = lambda x: sum(x) / len(x); parts = [mean(v), mean(v[:n // 2]), mean(v[n // 4:n // 4 + n // 2]), mean(v[n // 2:])]
        out[q] = dict(mean=parts[0], standard_deviation=math.sqrt(mean([(x - parts[0]) ** 2 for x in v])), largest_difference_between_averages=max(parts) - min(parts), min=min(v), max=max(v))
    d = out["CD"]; steady = all(math.isfinite(x) for w in out.values() for x in w.values()) and d["largest_difference_between_averages"] <= rule["largest_difference_between_drag_averages"] and d["standard_deviation"] <= rule["largest_drag_standard_deviation"]
    return dict(steps=n, meets_the_limits=steady, limits={k: v for k, v in rule.items() if not k.startswith("_")}, forces=out)


def summarise(out, row, code, seconds, memory, mesh, args, more=None):
    import su2_output; su2_output.save_triangles(mesh, out)                  # the run keeps its own skin triangles, so its pressures can be read on any computer
    log = (out / "run.log").read_text(errors="replace"); hist = out / "history.csv"; last = {}
    if hist.exists():
        rows = list(csv.reader(open(hist))); names = [n.strip().strip('"') for n in rows[0]]
        names = [n if names[:i].count(n) == 0 else f"{n}_{names[:i].count(n) + 1}" for i, n in enumerate(names)]      # SU2 names two time columns alike
        if len(rows) > 1: last = {n: float(v) for n, v in zip(names, rows[-1])}
    peak = max((float(r[names.index("rms[Rho]")]) for r in rows[1:]), default=0.0) if last else 0.0; fall = peak - last.get("rms[Rho]", peak)
    enough = fall >= (4.0 if row["solver"] == "RANS" else REF[row["aircraft"]].get("density_orders_below_peak", 0.0))        # the C608's own rule; other cases use SU2's 6-orders test
    good = enough and code == 0 and "All convergence criteria satisfied" in log and all(math.isfinite(v) for v in last.values())
    status = "TEST_ONLY" if args.iter else "CONVERGED" if good else "NOT_CONVERGED" if code == 0 else "CRASHED"
    s = dict(run_id=row["run_id"], computer=platform.system(), status=status, exit_code=code, steps=int(last.get("Inner_Iter", -1)) + 1,
             density_error_drop=last.get("relrms[Rho]"), density_error_below_peak=round(fall, 3), CL=last.get("CL"), CD=last.get("CD"), CY=last.get("CSF"),
             C_roll=last.get("CMx"), Cm=last.get("CMy"), C_yaw=last.get("CMz"), minutes=round(seconds / 60, 2),
             threads=args.threads, peak_memory_GB=round(memory, 2), su2_version=(re.search(r"Release (\d+\.\d+\.\d+)", log) or [None, None])[1], python_version=platform.python_version(), mesh=mesh.name, mesh_sha256=sha(mesh),
             config_sha256=sha(out / "run.cfg"), input_row=row)
    rule = json.loads((ROOT / "config/averaging_rule.json").read_text(encoding="utf-8")); s["counted_by"] = "finishing rule" if status == "CONVERGED" else ""
    if status == "NOT_CONVERGED" and row["solver"] == "Euler" and row["aircraft"] in ("Baseline", "Oblique") and last and (a := averages(rows[1:], names, rule)):      # D25: only if the finishing rule is not met, never for a crashed run
        s["average"] = a
        if a["meets_the_limits"] and rule["mentor_approved"] is True:
            status = s["status"] = "CONVERGED"; s["counted_by"] = "average"; s.update({k: a["forces"][q]["mean"] for k, q in (("CL", "CL"), ("CD", "CD"), ("CY", "CSF"), ("C_roll", "CMx"), ("Cm", "CMy"), ("C_yaw", "CMz"))})
    s.update(extra_records(out, row, last, rows[1:] if last else [], names if last else [], mesh, args, more or {})); s["seconds_per_step"] = round(seconds / s["steps"], 4) if s["steps"] > 0 else None
    (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    if "engine" in REF[row["aircraft"]] and code == 0 and (out / "surface_flow.csv").exists():      # is the engine intake really working?
        from intake_check import fan_face
        s["fan_face"] = fan_face(out); want = REF["_engine"]["intakes"]["FAN_FACE"]["mach"]
        if status == "CONVERGED" and abs(s["fan_face"]["fan_face_mach"] - want) > 0.05: s["status"] = "INTAKE_WRONG"
        if status == "CONVERGED" and row["aircraft"] == "Baseline" and not float(row.get("beta_deg") or 0) and abs(s["CY"]) > 0.01 * max(abs(s["CL"]), 0.02): s["status"] = "NOT_SYMMETRIC"      # a symmetric aircraft in straight air cannot be pushed sideways
        (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    return s


def extra_records(out, row, last, steps, names, mesh, args, more):
    """Everything else that may be useful later. Not used by any pass rule."""
    import importlib.metadata as md
    window = int(REF[row["aircraft"]].get("cauchy_steps", 100)) if row["solver"] == "Euler" else 500; tail = steps[-window:]
    spread = {}
    for q in ("CL", "CD", "CSF", "CMx", "CMy", "CMz"):
        if q in names and tail:
            v = [float(r[names.index(q)]) for r in tail]; m = sum(v) / len(v)
            spread[q] = dict(steps=len(v), mean=m, min=min(v), max=max(v), standard_deviation=math.sqrt(sum((x - m) ** 2 for x in v) / len(v)))
    m = identity.report(mesh.stem)
    files = {f.name: f.stat().st_size for f in sorted(out.iterdir()) if f.is_file()}
    try: numpy_version = md.version("numpy")
    except md.PackageNotFoundError: numpy_version = None
    return dict(more, final_step_values=last, last_steps_spread=spread,
                mesh_report=m, mesh_cells=m.get("cells"), mesh_points=m.get("points"), mesh_level=row["mesh"], jobs_at_once=args.jobs, machine=machine(), project=project_version(),
                versions=dict(su2=(re.search(r"Release (\d+\.\d+\.\d+)", (out / "run.log").read_text(errors="replace")) or [None, None])[1], python=platform.python_version(),
                              numpy=numpy_version), files_bytes=files)


def share_of(rows, share, stage):
    """The part of a stage one of several computers flies: share "2/4" = the 2nd of 4. Runs on the same mesh stay together as far as possible, so few meshes are built twice. Every run belongs to exactly one share."""
    from make_mesh import mesh_name, with_winner
    k, n = (int(x) for x in share.split("/")); assert 1 <= k <= n, "write the share as 2/4: the 2nd of 4 computers"
    groups = {}
    for r in rows:
        if not r["copy"] and r["first_needed"] == stage: groups.setdefault(mesh_name(with_winner(r)), []).append(r)                 # copies, and runs an earlier stage already flew, are not flown again
    chunks = [g[i:i + 4] for g in groups.values() for i in range(0, len(g), 4)]                         # four runs at a time, so a mesh with many runs can be spread over several computers
    out, before, total = [], 0, sum(map(len, chunks))
    for c in chunks:
        if (2 * before + len(c)) * n // (2 * total) == k - 1: out += c                                  # the middle of the chunk decides, so the shares are nearly equal
        before += len(c)
    return out


def copied(row):
    """True if this run was already flown, here or on another computer, with today's wing, mesh recipe and settings (finished.py). Such a run is kept, whether it counts or not."""
    from make_mesh import mesh_name, with_winner
    import finished; s, folder, problem = finished.look_up(row)
    if s is None and row["copy"] and problem == "never flown":                                           # the same condition was flown for an earlier stage, maybe on another computer: copy it instead of flying it again
        text = settings(with_winner(row), f"../../../meshes/{mesh_name(with_winner(row))}.su2")[0]
        for q in finished.of_stages(("3A1", "3A2", "3A3", "3A4", "3P", "3", "3T")):
            t, there, wrong = finished.look_up(q)
            if t and not wrong and t["status"] not in ("CRASHED", "TEST_ONLY") and (there / "run.cfg").read_text(encoding="utf-8") == text:
                shutil.copytree(there, folder); t.update(run_id=row["run_id"], input_row=with_winner(row), copied_from=there.name); (folder / "summary.json").write_text(json.dumps(t, indent=2) + "\n", encoding="utf-8"); print("copied", row["run_id"], "from", there.name); return True
    if s is None or problem or s["status"] in ("CRASHED", "TEST_ONLY"): return False
    if row["solver"] == "Euler" and row["mesh"] != "tutorial" and identity.current(*wanted_mesh(row)) and identity.report(wanted_mesh(row)[0])["su2_sha256"] != s.get("mesh_sha256"): print("flown on another copy of this mesh, so it is flown again:", row["run_id"]); return False
    print(f"already flown: {row['run_id']} ({s['status']})"); return True


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("ids", nargs="*"); a.add_argument("--stage"); a.add_argument("--threads", type=int, default=8)
    a.add_argument("--jobs", type=int, default=1); a.add_argument("--mesh-jobs", type=int); a.add_argument("--mesh-level", help="only rows with this mesh, e.g. coarse")
    a.add_argument("--computer", choices=("PC", "AWS")); a.add_argument("--share", help="2/4 = fly the 2nd of 4 parts of the stage, for several computers"); a.add_argument("--no-build", action="store_true", help="use only meshes copied from the PC"); a.add_argument("--accept-copied", action="store_true", help="do not fly runs again whose results were copied from another computer"); a.add_argument("--dry-run", action="store_true"); a.add_argument("--meshes-only", action="store_true", help="build the meshes and print the memory each run will need, without flying"); a.add_argument("--iter", type=int); args = a.parse_args()
    table = run_list.rows()
    pick = [r for r in table if r["run_id"] in args.ids or (args.stage and (r["first_needed"] == args.stage or r["stage"] == args.stage))]
    missing = set(args.ids) - {r["run_id"] for r in pick}
    if missing: sys.exit(f"not in the run list: {sorted(missing)}")
    if args.computer: pick = [r for r in pick if r["computer"] == args.computer]
    if args.mesh_level: pick = [r for r in pick if r["mesh"] == args.mesh_level]
    if args.share: pick = share_of(pick, args.share, args.stage)
    if args.accept_copied: pick = [r for r in pick if not copied(r)]
    wait = build_meshes(pick, args)
    if args.meshes_only: memory_table(pick); sys.exit(1 if wait else 0)
    with ThreadPoolExecutor(args.jobs) as pool: ok = list(pool.map(lambda r: run(r, args), pick))
    print(f"{sum(ok)} of {len(ok)} finished"); sys.exit(0 if all(ok) else 1)
