# Materials

## Computers

| Item | Used for |
|---|---|
| Amazon Web Services (AWS) rented computer, Intel or AMD processor, 64-bit Linux | Every result in this study |
| Personal computer (8-core Intel i9-10885H, 32 GB of memory, Windows 11) | Writing and first testing of the scripts. No result comes from it |

## Software

All downloaded software is used exactly as released. Nothing in it is edited.

| Software | Version | What it does here | What goes in | What comes out | License and source |
|---|---|---|---|---|---|
| Gmsh | 4.15.2 | Builds the aircraft shapes and divides the air around them into small cells (a mesh) | Shape file (.step), airfoil points, cell sizes | Mesh (.su2) and mesh report (.json) | GPL-2.0+, gmsh.info |
| SU2 | 8.6.0, OpenMP | Calculates how air flows through the mesh | Mesh (.su2), settings (.cfg) | Lift, drag, side force and turning effects (.csv), pressure on the skin (.csv), friction on the skin (.vtk) | LGPL-2.1, github.com/su2code/SU2 |
| RCAIDE-LEADS | 2.5.1 | Flies the 800-mile mission and adds up the fuel | Lift and drag tables, engine table, weight, flight path | Flight record (.csv), fuel burned | AGPL-3.0, pypi.org/project/RCAIDE-LEADS |
| Python | 3.13 | Runs the project scripts | Scripts | Files listed below | PSF, python.org |
| NumPy and SciPy | 2.5.1 and 1.18.0 (flow steps); 2.5.5 and 1.18.1 (mission steps) | Calculations inside the project scripts | Numbers | Numbers | BSD-3, pypi.org |
| pandas | 3.1.2 | Reads tables in the mission step | Tables | Tables | BSD-3, pypi.org |
| Docker | 29 | Keeps every program version the same on every computer | Recipe files (Dockerfile) | Two sealed program boxes, one for SU2 and one for RCAIDE | Apache-2.0 (engine), docker.com |
| Git and GitHub | 2.54 | Stores every version of the project with its date and time | All project files | Full change history | GPL-2.0, git-scm.com |

## Project scripts

These were written for this study with help from Claude, an AI assistant. All are plain text at github.com/markcwbox-creator/School-Project.

| Script | What it does |
|---|---|
| `experiment_matrix.py` | Writes the list of every run |
| `make_mesh.py`, `shapes.py` | Build the shapes and the Euler meshes |
| `find_engine_panels.py` | Lists which surfaces of NASA's file are inside the engine |
| `make_friction_mesh.py` | Adds thin layers of cells on the skin for friction (RANS) runs |
| `run_case.py` | Fills in SU2's settings, starts it, and decides whether a run counts |
| `get_files.py` | Downloads the data files and checks their fingerprints |
| `su2_example.py` | Runs SU2's own example |
| `gate.py` | Stops a stage until the validation before it has passed |
| `verify_setup.py` | Writes the Stage 0B pass or fail list |
| `compare_onera.py`, `compare_f8.py` | Compare simulations with wind-tunnel data |
| `pick_wing.py` | Chooses the wing design |
| `intake_check.py` | Measures the air entering the engine |
| `control_design.py`, `control.py` | Automatic control method, balance and control tests |
| `friction.py`, `aero_tables.py` | Friction drag, and the final lift and drag tables |
| `mesh_check.py`, `friction_check.py` | Error from the mesh, and error from the friction formula |
| `engine_table.py` | Engine thrust and fuel flow table |
| `mission/fly.py`, `check_mission.py` | Fly the mission, then check it without RCAIDE |
| `repeat_check.py` | Compares the repeated runs |
| `measured_errors.py` | Turns the measured errors into the uncertainty numbers |
| `uncertainty.py` | Final conclusion with its uncertainty |

## Data

| Data | Used for | Source |
|---|---|---|
| C608 shape file | The original aircraft, and the body of the oblique one | NASA, Third AIAA Sonic Boom Prediction Workshop |
| ONERA M6 wing shape and pressures | Stage 1 | Schmitt and Charpin (1979), copy from NASA Glenn |
| F-8 oblique-wing model shape and forces | Stage 2, and the oblique wing's shape and airfoils | Kennelly et al. (1999), NASA/TM-1999-209579 |
| F-8 oblique-wing motion equations and response graphs | Test of the control method | Alag et al. (1986), NASA TM-88269 |
| Engine data for a 55-tonne concept aircraft | Engine table | Berton et al. (2020), NASA |
| Supersonic engine table | Check of the engine table | MIT pyNA project |
| Gas properties | Engine table | McBride et al. (2002), NASA |
| Handling and control limits | Stage 4B | MIL-F-8785C; SAE AS94900 |
| Maximum design gross weight, 25,000 lb | Starting weight | Lockheed Martin X-59 product card |

Every download is listed with its web address, date and digital fingerprint (SHA-256) in `docs/downloads_log.csv`.
