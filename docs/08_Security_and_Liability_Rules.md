# Security and liability rules (DO NOT DO)

**Status:** binding for everyone working on this project, human or AI assistant. These rules apply at every stage: setup, calibration, validation, production runs and write-up. No exception is allowed for convenience or deadlines. If a task seems to require breaking a rule, stop and record the problem instead.

**Enforcement:** `scripts/tests/test_security_rules.py` fails automatically if:
- any project script uses a prohibited loading function (rule S1), or
- any downloaded file is missing from `docs/downloads_log.csv`, or does not match its recorded SHA-256 fingerprint (rule S2).

Run it before every commit:
```
python -X utf8 scripts/tests/test_security_rules.py
```

---

## S1. Never load executable-object files ("pickles") from outside this project

**DO NOT** open any of the following unless this project created the file on this PC:
- `.pkl` / `.pickle` files
- `.joblib` files
- `.npy` / `.npz` files saved with `allow_pickle=True`
- `.pt` / `.pth` files
- `.dill` files
- `shelve` databases

That includes files from NASA, a classmate, a forum, GitHub or any website.

**DO NOT** use these functions on any file in this project, at all:
- `pickle.load`, `pickle.loads`
- `joblib.load`
- `numpy.load(..., allow_pickle=True)`
- `pandas.read_pickle`
- `torch.load`
- `dill.load`, `cloudpickle.load`
- `shelve.open`
- `yaml.load` without `SafeLoader`
- `eval` or `exec` on text read from a file

**Why:** these formats can contain hidden instructions that run on your PC the moment the file is opened. Published advisory CVE-2020-13092 describes exactly this for scikit-learn's `joblib.load`. Its older version 0.19.2, which SUAVE needs, still has that behaviour.

**What to do instead:**
- Exchange data between tools **only as plain text**: CSV, TXT, JSON, or the SU2 `.cfg` / `.dat` / `.csv` history files. SUAVE's `training_file` option reads plain text with `numpy.loadtxt`, which cannot run code.
- Treat any surrogate model as rebuilt from the plain-text table each time, never saved and reloaded as an object.

## S2. Download only from trusted official sources, and log every download

**Allowed sources:**
- NASA domains: `ntrs.nasa.gov`, `lbpw.larc.nasa.gov`, `lbpw-ftp.larc.nasa.gov`, `nasa.gov`
- The official site or GitHub organisation of each tool listed in [07_Materials_List.md](07_Materials_List.md): `python.org`, `pypi.org`, `openvsp.org`, `github.com/su2code`, `gmsh.info`, `github.com/suavecode`, `github.com/OpenMDAO`, `github.com/JSBSim-Team`, `paraview.org`, `microsoft.com`, `git-scm.com`
- `github.com/nasa/refine` and `acdl.mit.edu/ESP` (Engineering Sketch Pad), approved by the user on 24 December 2026 for a mesh test
- The helper libraries that SU2's own build files name, only at the exact versions SU2 8.6.0 asks for: `github.com/SciCompKL` (CoDiPack, MeDiPack, OpDiLib), `github.com/mesonbuild/meson`, `github.com/ninja-build/ninja`, `github.com/pcarruscag/MEL` and `gitlab.com/libeigen/eigen` (Eigen's official home). Approved by the user on 25 December 2026 to build SU2 with its discrete adjoint for a mesh test
- Publishers' open-access pages reached through a DOI (`doi.org`, `mdpi.com`)
- Any U.S. government agency's own site (`.gov` or `.mil`, for example `faa.gov`, `nist.gov`, `dtic.mil`, `ecfr.gov`), for documents and data only, never programs. Approved by the user on 21 December 2026. Before downloading, check: the address uses `https`, the domain is exactly the agency's own, and the file is what it claims (a PDF starts with `%PDF`). Foreign governments' sites are not allowed.
- For the mesh work on the night of 26 December 2026 only, the user also allowed software from U.S. government sites, verified university sites, and open-source software released by the EU or a major company. Nothing was downloaded under this permission.

**DO NOT:**
- download from mirrors, file-sharing sites, forums, "free CAD model" sites, or links found inside other downloads;
- download "a 737 model" or any geometry without published wind-tunnel data from the same organisation;
- use anything whose source cannot be cited in the report.

**Every download must:**
1. go in its own folder. Papers go in `docs/papers/<topic>/` and data in `data/downloads/<source>/`;
2. get one line in `docs/downloads_log.csv`: local path, exact URL, date, SHA-256 fingerprint, type and licence;
3. be checked against its logged fingerprint. The automatic test does this, so a file changed after download is caught.

## S3. Downloaded files are data, never programs

**Allowed to open:**
- PDF reports
- geometry (`.stp`, `.step`, `.igs`, `.iges`, `.vsp3`)
- meshes (`.su2`, `.msh`, `.cgns`)
- plain-text tables (`.csv`, `.txt`, `.dat`)

Open them only with the program meant for that type: a PDF reader, Gmsh, OpenVSP or SU2. Read text tables with `numpy.loadtxt` or `pandas.read_csv`.

**DO NOT:**
- run any script, `.exe`, `.bat`, `.ps1`, `.py`, macro or notebook that came bundled with downloaded data;
- open downloaded Office files with macros enabled.

The only programs ever run are the official installers and releases listed in the materials list.

## S4. The old Python 3.7 environment is quarantined

> **Retired 2026-12-17:** SUAVE and this environment are no longer used (docs 10 and 11). The rule stands for as long as the folder exists.

The Python 3.7.9 + scikit-learn 0.19.2 environment exists only to run unmodified SUAVE 2.5.2. Python 3.7 has had no security fixes since June 2023.

**DO NOT:**
- use it for anything except running SUAVE on this project's own plain-text SU2 result files;
- install any package into it beyond the pinned list in the materials list;
- use it to download anything, open web pages, or read files from outside this project;
- make it the default `python` on the PC. It lives in its own folder, and Python 3.13 stays the default.

## S5. Never modify third-party software

**DO NOT** edit, patch or "fix" SUAVE, SU2, OpenVSP, Gmsh, pyCycle or any other downloaded tool.

**Why:** the study depends on standard, citable, unmodified releases, and edits could introduce new errors that would have to be defended.

**If a tool has a bug:** record it, then choose one of these: an unmodified alternative path in the same tool, an official older environment it was written for (see S4), or code in this project's own `scripts/` folder.

## S6. Keep the public repository clean

The GitHub repository is public (Q12 is still open). **DO NOT** commit:
- passwords, API keys or access tokens;
- e-mail addresses or other personal information;
- `.env` files;
- any file under a licence that forbids redistribution.

Before adding a downloaded file to the repository, check its licence in `docs/downloads_log.csv`.

## S7. Use test data inside its documented limits

Wind-tunnel data are used only within the conditions the source report says are reliable. Example: NASA TM-1999-209579 reports poor repeatability for some transonic runs above about 10° angle of attack, and applied no blockage or buoyancy corrections. Any comparison outside those limits must be labelled as such in the report.

## S8. A person must be able to audit everything

Set by the user on 2026-12-17.

- **Project code, settings, inputs, results and logs** are kept in plain text (Python, JSON, CSV, Markdown). No result may exist only inside a binary file.
- **Every reported number must be traceable** to its run: the settings, the geometry file's SHA-256, the mesh, the software version and the raw output.
- **Every calculation step must be repeatable by hand** on at least one worked example.
- **Any container must be built from a readable recipe** in this repository, with every package named, versioned and fingerprinted.
- **Limit, stated openly:** compiled third-party files (parts of SU2, Gmsh, numpy, vtk and Python itself) cannot be read line by line. For these the audit checks that they are the official files (published SHA-256 where available), scans them, and tests their answers against known results such as ONERA M6 and the F-8 wind-tunnel data.

---

## Liability statement (for the report)

> All software used in this study is unmodified, officially released, and listed with its version, licence and source in the Materials section. All external data were obtained from U.S. government (NASA) or open-access publisher sources, are logged with their download URL, date and SHA-256 checksum, and were opened only as data (documents, geometry, plain-text tables). No serialized executable objects (e.g., Python pickle files) from any external source were loaded at any stage. Third-party compiled files were not audited line by line; they were obtained from official sources, checked against published fingerprints where available, and their results tested against published data.

*Draft: confirm every sentence is still true when the study is finished, before using it in the report.*
