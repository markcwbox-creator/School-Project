"""Ties every mesh and every result to the CONTENTS of the files it came from, never only to a file name.

  - Each mesh report (meshes/<name>.json) holds  made_from   = one fingerprint of the shape files, mesh settings, mesh scripts and Gmsh version it was made with
                                                 su2_sha256  = the fingerprint of the finished mesh file
  - A mesh may be used only if both still match (current). An older one is moved to meshes/outdated/, never deleted, and built again.
  - Each run keeps a copy of its own mesh report in summary.json (mesh_facts), so skin areas and cell counts always belong to the mesh that was really flown.
Guards against: test meshes and results of an older mesh being reused because they had the right name (audit of 22 December)."""
import functools, hashlib, importlib.metadata, json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; MESHES = ROOT / "meshes"; _known = {}
AIRFOILS = [f"validation/f8_owra/{n}.txt" for n in ("OW_70-10-14", "OW_70-10-12", "SC2-0714")]; NASA = "geometry/c608_boomworkshop_v5_whole.stp"
SHAPE_FILES = {"ONERA": ["validation/onera_m6/nasa_glenn/foilmod.txt"], "F8": AIRFOILS[:2], "Baseline": [NASA, "config/engine_panels.json"],
               "Oblique": [NASA, "config/engine_panels.json", "scripts/c608_geometry.py", *AIRFOILS]}
SIZES = {"ONERA": None, "F8": "F8_OWRA", "Baseline": "C608", "Oblique": "C608"}


def sha(path):
    """SHA-256 of a file. Remembered until the file changes, because a mesh can be several GB."""
    path = Path(path); st = path.stat(); key = (str(path.resolve()), st.st_mtime_ns, st.st_size)
    if key not in _known:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
        _known[key] = h.hexdigest()
    return _known[key]


def text_sha(path):
    """The same for a text file, ignoring how Windows and Linux end their lines, so both computers get the same answer."""
    path = Path(path); st = path.stat(); key = ("text", str(path.resolve()), st.st_mtime_ns, st.st_size)
    if key not in _known: _known[key] = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    return _known[key]


@functools.cache
def gmsh_version(): return importlib.metadata.version("gmsh")


def settings_only(v):
    """Leaves out notes (names starting with _ or ending in status), so rewording a note does not make a mesh outdated."""
    return {k: settings_only(x) for k, x in v.items() if not k.startswith("_") and not k.endswith("status")} if isinstance(v, dict) else v


def fingerprint(**parts): return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def euler_mesh(name, row, size_factor):
    d = settings_only(json.loads((ROOT / "config/design.json").read_text(encoding="utf-8"))); craft = row["aircraft"]
    return fingerprint(name=name, size_factor=round(size_factor, 9), gmsh=gmsh_version(), sizes=d["mesh_sizes_medium_m"].get(SIZES[craft]), rule=d["mesh_rule"], wing=d["oblique_wing"] if craft == "Oblique" else None,
                       files={f: sha(ROOT / f) if f == NASA else text_sha(ROOT / f) for f in ["scripts/make_mesh.py", "scripts/shapes.py", *SHAPE_FILES[craft]]})


def friction_mesh(name, first_layer_m, skin_sha256):
    c = settings_only(json.loads((ROOT / "config/friction_mesh.json").read_text(encoding="utf-8")))
    return fingerprint(name=name, first_layer_m=float(f"{first_layer_m:.9g}"), skin=skin_sha256, gmsh=gmsh_version(), settings=c, files={f: text_sha(ROOT / f) for f in ("scripts/make_friction_mesh.py",)})


def report(name):
    f = MESHES / f"{name}.json"; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def current(name, made_from):
    """True only if the mesh exists, was made from exactly these inputs, passed its checks, and the file has not changed since."""
    r, f = report(name), MESHES / f"{name}.su2"
    return bool(r) and f.exists() and r.get("made_from") == made_from and "FAIL" not in r.get("checks", {}).values() and r.get("su2_sha256") == sha(f)


def failed(name, made_from):
    """True if this exact mesh was built and failed its checks. A report left over from other settings does not count."""
    r = report(name); return r.get("made_from") == made_from and "FAIL" in r.get("checks", {}).values()


def set_aside(name):
    """Moves an outdated mesh and its report out of the way. Nothing is deleted."""
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()); moved = []
    for end in (".su2", ".json", ".log"):
        f = MESHES / (name + end)
        if f.exists(): (MESHES / "outdated").mkdir(parents=True, exist_ok=True); f.replace(MESHES / "outdated" / f"{stamp}_{name}{end}"); moved.append(end)
    if ".su2" in moved: print("outdated mesh moved to meshes/outdated:", name, flush=True)


def mesh_facts(s):
    """The report of the mesh a run was really flown on. s = the run's summary.json."""
    if s.get("mesh_report"): return s["mesh_report"]
    r = report(Path(s["mesh"]).stem)
    if not s.get("mesh_sha256") or r.get("su2_sha256") != s["mesh_sha256"]: raise SystemExit(f"{s.get('run_id')}: its mesh report is missing or belongs to another mesh. Fly the run again")
    return r


def flown_mesh(s):
    """The mesh file of a run, only if it is still exactly the one that was flown."""
    here = [f for f in (MESHES / s["mesh"], MESHES / "old_tests" / s["mesh"], *sorted((MESHES / "outdated").glob(f"*_{s['mesh']}"))) if f.exists()]
    for f in here:
        if sha(f) == s.get("mesh_sha256"): return f
    raise SystemExit(f"{s.get('run_id')}: {'meshes/' + s['mesh'] + ' is not the mesh this run was flown on' if here else 'its mesh ' + s['mesh'] + ' is not on this computer'}")


def record_inputs(check_file, files):
    """Saves next to a check file which results it was worked out from, by their contents. gate.py refuses the check if any of them changed or a new one appeared since."""
    check_file = Path(check_file); check_file.with_name(check_file.name + ".inputs.json").write_text(json.dumps({Path(f).resolve().relative_to(ROOT).as_posix(): text_sha(f) for f in sorted(map(Path, files))}, indent=1) + "\n", encoding="utf-8")


def inputs_changed(check_file, files):
    """What changed since the check was made. files = the inputs that exist now. Empty list = nothing."""
    f = Path(check_file); f = f.with_name(f.name + ".inputs.json")
    if not f.exists(): return ["its list of inputs is missing"]
    old = json.loads(f.read_text(encoding="utf-8")); now = {Path(p).resolve().relative_to(ROOT).as_posix(): p for p in files}
    return [f"{k} is newer than this check" for k, p in now.items() if old.get(k) != text_sha(p)]
