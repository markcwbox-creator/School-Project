# SUAVE environment: plan, test and results (17 December 2026)

## 1. Plan (approved by the user 2026-12-17)

Run the **official, unmodified SUAVE 2.5.2** in a quarantined Python 3.7.9 environment, using the libraries it was written for. Then test that SUAVE reads an SU2 lift/drag table through its built-in `training_file` option.

## 2. What was installed

Everything went into `tools/`, which is not uploaded to GitHub. The setup can be rebuilt with `setup/setup_suave_env.ps1`.

| Item | Version | Source | Check |
|---|---|---|---|
| Python | 3.7.9 | python.org official installer | Windows Authenticode signature **valid**, signed by "Python Software Foundation". Installed per-user into `tools/python37_suave`, not added to PATH, no file associations, no launcher. The default `python` is still 3.13.13 |
| SUAVE | 2.5.2 | GitHub release zip `suavecode/SUAVE/archive/refs/tags/2.5.2.zip` | Unpacked into `tools/suave-2.5.2`. Never edited |
| numpy, scipy, scikit-learn, matplotlib, plotly | 1.16.6, 1.2.3, 0.19.2, 3.0.3, 4.14.3 | PyPI, binary wheels only | Exact versions in `setup/requirements_suave_py37.lock.txt` |
| pyKriging | 0.2.0 | PyPI source archive | SHA-256 matches PyPI. `setup.py` read before install (harmless). Importing pyKriging loads **none** of its bundled `.pkl` files (that code is commented out in the package). Its `loadModel` function uses `dill.load` and is never called (rule S1) |
| dill, inspyred | 0.3.7, 1.0.2 | PyPI wheels | Dependencies of pyKriging |

All downloads are logged in `docs/downloads_log.csv` with their SHA-256 values.

## 3. Test

The test script is `scripts/suave_env/test_suave_su2_table.py`. It writes a synthetic SU2-format table, loads it through SUAVE's own `SU2_inviscid_Super` class, and checks lift at the table points, the drag SUAVE returns, and whether SUAVE returns values outside the table's angle band.

## 4. Results: three blocking findings

### Finding 1: Windows blocks scikit-learn 0.19.2

```
from sklearn import svm
ImportError: DLL load failed: An Application Control policy has blocked this file.
```

Windows Application Control (a Windows 11 security feature) refuses to load scikit-learn 0.19.2's compiled SVM library. That file is an unsigned binary from 2018. SUAVE imports `sklearn.svm` when it starts, so `import SUAVE` fails in this environment.

- The other compiled libraries do load: `sklearn.gaussian_process`, `sklearn.neighbors`, SciPy and Matplotlib.
- **No attempt was made to get around the block.** It is a security control on this PC. Weakening it would contradict the project's security rules.

### Finding 2: the official SUAVE 2.5.2 does not run on Python 3.10 or newer

Tested with Python 3.11.9 and scikit-learn 1.3.2. The import fails in SUAVE's bundled `pint` plug-in:

```
from collections import MutableMapping
ImportError: cannot import name 'MutableMapping' from 'collections'
```

`collections.MutableMapping` was removed in Python 3.10, so **unmodified** SUAVE 2.5.2 needs Python 3.9 or older.

The copy in `School/SUAVE` runs on 3.11 only because **three of its files differ from the official release**. Someone patched it:
- `Plugins/pint/compat.py`
- `Plugins/pint/quantity.py`
- `Methods/Aerodynamics/AERODAS/post_stall_coefficients.py`

That copy therefore does not meet the no-modification rule (S5).

### Finding 3: SUAVE's SU2 analyses use SU2 for lift only, never drag

This was found by reading the official source, `SUAVE/Analyses/Aerodynamics/`:
- **`SU2_inviscid_Super.evaluate` (supersonic):** sets `inviscid_drag = np.zeros(...)`, with the comment "zeros are a placeholder for possible future implementation".
- **`SU2_inviscid.evaluate` (subsonic):** does the same.
- **`SU2_Euler_Super` and `SU2_Euler`:** build the aircraft's drag from SUAVE's own empirical ("handbook") methods instead: parasite drag, induced drag, and compressibility/wave drag calculated from SUAVE's parametric description of wings, fuselage and nacelles.

What this means for the study:
1. **SU2's drag is never used.** Drag, and wave drag in particular, is exactly where an oblique wing is expected to differ from the C608. With SUAVE's built-in SU2 path, the fuel comparison would rest on handbook drag formulas, not on SU2.
2. **The drag build-up needs a full SUAVE description of the aircraft** (wing sections, fuselage, nacelles). That is effectively a **second geometry**, which contradicts the one-geometry-file decision.

Because of finding 1, the test stopped at `import SUAVE`. Checks (b)–(d) did not run. Finding 3 comes from the source code, not from a run.

## 5. Options (decision needed)

| Option | What it means | Pros | Cons |
|---|---|---|---|
| **A. SUAVE for the mission only; SU2 supplies all aerodynamics** | Official SUAVE 2.5.2, unmodified, on **Python 3.9** (the newest it imports on) with current, signed scikit-learn. SUAVE flies the mission, standard atmosphere, engine and fuel. Lift **and** drag come from the SU2 table through a small aerodynamics class written in this project's own `scripts/` folder, using SUAVE's normal plug-in structure without editing any SUAVE file. | Keeps one geometry. SU2 drag (including wave drag) drives the fuel result. No scikit-learn 0.19.2 and no blocked file. SUAVE is unmodified | Python 3.9 has had no security fixes since October 2025 (same quarantine rules as S4). The aerodynamics class is your own code to explain, already backed by Zhang et al. (2018) Sec. 5.2 |
| B. SUAVE's built-in SU2 path as published | SU2 lift plus SUAVE handbook drag | Closest to "SUAVE as shipped" | Blocked on this PC (finding 1). SU2 drag ignored (finding 3). Needs a second geometry |
| C. Drop SUAVE; mission in the project's own code | Fuel integration in `scripts/` (or JSBSim) | Fewest dependencies | Loses the published mission tool you chose |

**Recommendation: A.** It is the only option that is unmodified, not blocked by Windows, single-geometry, and lets SU2 drag decide the result.

## 6. What stays valid

- The Python 3.7.9 install is clean and quarantined. It can be deleted if option A is chosen, since Python 3.9 would replace it.
- The F-8 calibration cases (`config/calibration_f8.json`) do not depend on SUAVE and can proceed.

## Update 2026-12-17 — superseded

- **Finding 1 cause:** Windows **Smart App Control** (policy `0283ac0f-…`, CodeIntegrity events 3033/3077). It blocked the unsigned 2018 `libsvm`/`liblinear` files because they have no cloud reputation. The installed file is byte-identical to the official PyPI wheel (`libsvm.cp37-win_amd64.pyd` SHA-256 `3d281def…`). No scikit-learn release, old or new, is Authenticode-signed. Smart App Control was left on.
- **Decision:** switch to RCAIDE, SUAVE's maintained successor. See `docs/11_RCAIDE_Review.md`.
