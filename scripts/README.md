# Project scripts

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
| `gate.py` | Stops a stage until the validation before it has passed, and is newer than the runs it judged |
| `identity.py` | Fingerprints that tie every mesh, run and check to the contents of the files it came from |
| `run_list.py` | The one list of runs the study must have; removes or adds runs with a reason |
| `finished.py` | Decides whether a finished run still belongs to today's wing, mesh and settings |
| `pack_results.py` | Packs AWS's results so that they cannot overwrite the PC's |
| `tests/rehearsal.py`, `tests/make_fake_study.py` | Rehearse the whole study with made-up runs in a throwaway folder |
| `tests/test_averaging_rule.py` | Checks which runs may count by their average (step 24, draft rule), on saved design tests and made-up numbers |
| `../extra/run_stage.sh`, `tests/test_shares.py` | Fly one share of a stage on a borrowed computer (steps 3, 11 and 12), and check that the shares cover every run exactly once |
| `tests/test_mesh_cap.py` | Checks the 1% cap on the mesh error of drag with made-up numbers |
| `tests/test_silent_failures.py` | Damages a rehearsal on purpose and checks that every damage is noticed |
| `verify_setup.py` | Writes the Stage 0B pass or fail list |
| `qualify.py` | Compares low with high resolution on the C608 (Stages 2B and 5) |
| `matrix_tables.py` | Writes the run matrices into the procedure from the run list |
| `compare_onera.py`, `compare_f8.py` | Compare simulations with wind-tunnel data |
| `pick_wing.py` | Chooses the wing design |
| `intake_check.py` | Measures the air entering the engine |
| `control_design.py`, `control.py` | Automatic control method, balance and control tests |
| `friction.py`, `aero_tables.py` | Friction drag, and the final lift and drag tables |
| `swap_speed.py` | If the low resolution fails Stage 2B: what must be flown at high resolution instead |
| `mesh_diagnosis.py`, `false_friction.py` | Why the ONERA meshes disagreed: one-change tests and two checks with known answers |
| `mesh_error.py` | Mesh-error method of Eça and Hoekstra (2014), with its own test |
| `mesh_check.py`, `friction_check.py` | Error from the mesh, and error from the friction formula |
| `engine_table.py` | Engine thrust and fuel flow table |
| `mission/fly.py`, `check_mission.py` | Fly the mission, then check it without RCAIDE |
| `repeat_check.py` | Compares the repeated runs |
| `measured_errors.py` | Turns the measured errors into the uncertainty numbers |
| `uncertainty.py` | Final conclusion with its uncertainty |
