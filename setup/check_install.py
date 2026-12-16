"""check_install.py - reports which tools of the project toolchain are present, with versions.
Usage (from the repo root):  python setup/check_install.py      -> also writes results/env_check.txt
"""
import importlib
import platform
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
lines = [f"Python {platform.python_version()} on {platform.platform()}"]

for mod, label in [("numpy", "numpy"), ("scipy", "scipy"), ("pandas", "pandas"), ("matplotlib", "matplotlib"),
                   ("sklearn", "scikit-learn"), ("gmsh", "gmsh"), ("jsbsim", "jsbsim"),
                   ("pycycle", "pyCycle"), ("openmdao", "OpenMDAO"), ("openvsp", "OpenVSP API")]:
    try:
        m = importlib.import_module(mod)
        ver = m.GetVSPVersion() if mod == "openvsp" else getattr(m, "__version__", "?")
        lines.append(f"[ok]      {label:13s} {ver}")
    except Exception as e:  # noqa: BLE001
        lines.append(f"[MISSING] {label:13s} {type(e).__name__}: {e}")

for name, exe in [("SU2 (OpenMP)", ROOT / "tools/SU2-omp/bin/SU2_CFD.exe"),
                  ("SU2 (MPI)", ROOT / "tools/SU2/bin/SU2_CFD.exe")]:
    if not exe.exists():
        lines.append(f"[MISSING] {name}: {exe} not found - run setup/setup_windows.ps1")
        continue
    r = subprocess.run([str(exe)], capture_output=True, text=True)
    ok = "configuration file" in (r.stdout + r.stderr)   # SU2 complains about a missing .cfg = it started
    lines.append(f"[{'ok' if ok else 'BROKEN'}]{' ' * (6 if ok else 2)}{name} "
                 f"{'' if ok else '(exit %d - for the MPI build this usually means Microsoft MPI is not installed)' % r.returncode}")

for name, cmd in [("mpiexec (MS-MPI)", "mpiexec"), ("ParaView", "paraview"), ("git", "git")]:
    lines.append(f"[{'ok' if shutil.which(cmd) else 'MISSING'}]{' ' * (6 if shutil.which(cmd) else 1)}{name}")

out = "\n".join(lines)
print(out)
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "env_check.txt").write_text(out + "\n")
