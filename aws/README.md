# Running the experiment on AWS

The PC builds and tests the study. AWS does the real runs. Both use the same scripts, settings and program versions.

**Not tested yet:** these steps were written on the PC and have not been run on an AWS machine. Do steps 4 and 5 first.

## Before you start

- **The account and the bill are yours.** Use an account that a parent or teacher has approved.
- Set a spending alert first: AWS console → *Billing* → *Budgets*.
- Never put an AWS password or access key in this folder or on GitHub. No script here asks for one.
- **You pay for as long as the machine exists and is running**, even when it is doing nothing.

## What to rent

| Need | Choice | Why |
|---|---|---|
| Type | A compute machine with Intel or AMD processors (family `c7i` or `c7a`). Not `g` types such as `c7g`. | SU2's official Linux program is for Intel and AMD only |
| Memory | About 2.5 GB per million mesh cells, for each run at the same time | Measured: 2.1 (ONERA), 2.5 (F-8 and C608) |
| Biggest friction-free run | 28 GB (fine C608 mesh, 11.2 million cells) | Same rule |
| Friction (RANS) runs | About 7.4 GB per million mesh **points**. The C608 on its coarse skin has 4.3 million points, so about 32 GB. The medium skin has not been built and will need more, possibly 60 to 100 GB. Rent 128 GB for these four runs, or check the size first | Measured on one short ONERA test: 8.0 GB for 1.08 million points. An estimate for the C608 |
| Disk | 200 GB | Meshes and saved results |
| System | Amazon Linux 2023 or Ubuntu, 64-bit x86 | |

With 8 threads per run, a machine with 64 virtual processors does 8 runs at the same time. All 401 friction-free runs need about 237 to 569 hours of 8-thread work, estimated from PC runs, so about 30 to 71 hours at 8 runs at a time. Most of that is the medium C608 mesh. An AWS processor may be faster or slower: the small test in step 4 will show it. Check AWS's price page for today's prices. Spot machines are cheaper but can be stopped at any moment. That is safe here, because finished runs are skipped when a stage is repeated.

## Steps

1. Start the machine and connect to it.
2. Install the tools. On Amazon Linux:
   ```
   sudo dnf install -y docker git tmux && sudo systemctl start docker && sudo usermod -aG docker $USER
   ```
   Log out and back in.
3. Get the project and set it up. The setup checks every download against its fingerprint and stops if one does not match.
   ```
   git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project && sh aws/setup.sh
   ```
4. **Small test.** This should give a lift coefficient of 0.2843 and a drag coefficient of 0.01069, the same as on the PC.
   ```
   sh aws/box.sh python scripts/run_case.py 1_ONERA_M0.84_A+3.06_coarse
   ```
5. **Verify the setup (Stage 0B).** Do not start Stage 1 until it prints `SETUP VERIFIED`. The list is saved in `results/verification/aws.csv`.
   ```
   sh aws/run_stage.sh 0
   sh aws/run_stage.sh 0B
   ```
6. Run one stage at a time. Read the result before starting the next stage.
   ```
   sh aws/run_stage.sh 1
   ```
   The order is 0, 0B, 1, 2, 3, 3B, 4, 5, 6, 7. To keep a stage running after you disconnect, start it inside `tmux`.
7. Copy the `results` and `meshes/*.json` files back to the PC.
8. **Terminate the machine.** Then check the console to make sure nothing is still running.

## Changing the experiment

| To change | Edit | Then |
|---|---|---|
| Speeds, sweeps, angles, wing designs, mesh targets | `config/experiment.json` | `python scripts/experiment_matrix.py` |
| Wing area, pivot place, gap, cell sizes | `config/design.json` | Delete the old meshes and the affected folders in `results/runs` |
| Weight, distance, climb, engine size, uncertainty | `config/mission.json` | Repeat stages 6 and 7 |
| Engine assumptions | `config/engine.json` | Repeat stages 0, 6 and 7 |
| Solver settings | `config/su2_euler_template.cfg` | Delete `results/runs` |

Finished runs are skipped. If you change a shape or a solver setting, delete the old results first, or old and new results will be mixed.

**Do not edit files in `config` or `scripts` while a stage is running.** Later runs in that stage would fail or use mixed settings.

## If something goes wrong

| Message | Meaning |
|---|---|
| `NOT_CONVERGED` | SU2 stopped at 3,000 steps without settling. The result is not used. |
| `CRASHED` | SU2 stopped with an error. Read `results/runs/<run>/run.log`. If it ran out of memory, use fewer `JOBS`. |
| `INTAKE_WRONG` | The air at the engine fan face is not within 0.05 of Mach 0.40. The result is not used. |
| `NOT_SYMMETRIC` | The original C608 is pushed sideways by more than 1% of its lift in straight air. Something is wrong with the mesh or the settings. The result is not used. |
| `MESH FAILED ITS CHECKS` | Read `meshes/<name>.json` and `meshes/<name>.log`. |
| `SPEED_LIMITED` | The engine cannot hold that speed. The flight is repeated slower and marked. |
| `BELOW_ENGINE_TABLE` | The descent needs less thrust than the table covers. Use a slower descent rate. |
