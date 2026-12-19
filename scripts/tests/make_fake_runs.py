"""Makes FAKE finished SU2 runs so the steps after SU2 can be tested before any real run exists.
The numbers come from a simple textbook formula, not from a simulation, and mean nothing about either aircraft."""
import json, shutil, sys
from pathlib import Path
out = Path(sys.argv[1]); shutil.rmtree(out, ignore_errors=True)
wave = {0.4: 0, 0.5: 0, 0.8: 0, 0.9: .001, 0.95: .004, 1.05: .008, 1.1: .008, 1.2: .0075, 1.4: .007}
sweeps = {0.4: (0, 15, 30), 0.5: (0, 15, 30), 0.8: (15, 30, 45)}
for craft in ("Baseline", "Oblique"):
    for m, w in wave.items():
        for sw in (("",) if craft == "Baseline" else sweeps.get(m, (30, 45, 60))):
            for a in (-2, 0, 2, 4):
                extra = 0 if craft == "Baseline" else 1e-6 * (sw - {0.4: 0, 0.5: 0, 0.8: 30, .9: 45}.get(m, 60)) ** 2
                CL = 0.05 * a + 0.06; CD = 0.004 + w * (1 if craft == "Baseline" else 0.9) + extra + (0.30 if craft == "Baseline" else 0.25) * CL ** 2
                rid = f"FAKE_{craft}_S{sw}_M{m:.2f}_A{a}"; (out / rid).mkdir(parents=True)
                row = dict(run_id=rid, stage="T", aircraft=craft, solver="Euler", mesh="medium", mach=str(m), sweep_deg=str(sw), alpha_deg=str(a), aspect_ratio="8", pivot_pct="50", note="FAKE")
                (out / rid / "summary.json").write_text(json.dumps(dict(run_id=rid, status="CONVERGED", CL=CL, CD=CD, aircraft_skin_m2=225.0 if craft == "Baseline" else 250.0, input_row=row)))
