# Running the high-resolution part on AWS

The PC does the low resolution: every friction-free run on the coarse, between and medium meshes, every comparison and every decision. AWS does only the **high resolution**: the friction (RANS) runs and the fine C608 meshes, which need more memory than the PC has. The procedure is [docs/12_Full_Procedure.md](../docs/12_Full_Procedure.md). Where this page and document 12 differ, document 12 is right.

**Not tested yet:** these steps were written on the PC and have not been run on an AWS machine. Steps 4 and 5 check the machine before anything expensive starts.

## Before you start

- **The account and the bill are yours.** Use an account that a parent or teacher has approved.
- Set a spending alert first: AWS console → *Billing* → *Budgets*.
- Never put an AWS password or access key in this folder or on GitHub. No script here asks for one.
- **You pay for as long as the machine exists and is running**, even when it is doing nothing.

## What to rent

| Need | Choice | Why |
|---|---|---|
| Type | `c7i.16xlarge` or `c7a.16xlarge` (Intel or AMD). Not `g` types such as `c7g` | SU2's official Linux program is for Intel and AMD only |
| Processors | 64 virtual processors | Friction runs use all of them, one run at a time |
| Memory | 128 GB | Friction runs need about 7.4 GB for each million mesh points (measured on one ONERA test: 8.0 GB for 1.08 million points). **128 GB is probably too little for the C608.** With today's mesh rules the oblique C608's coarse skin has 0.53 million triangles, so with about 40 layers the friction mesh has about 11 million points: about 80 GB. The medium skin (1.00 million triangles) would need about 150 GB and the fine skin about 290 GB (estimates; none of them has been built). `r7i.16xlarge` and `r7a.16xlarge` have the same 64 virtual processors and 512 GB. Build the meshes first with `--meshes-only` (procedure, step 22) and choose the computer from its answer |
| Disk | 200 GB | Meshes and saved results |
| System | Amazon Linux 2023 or Ubuntu, 64-bit x86 | |

**How much:** 42 runs in the current plan (document 12, Full run matrix, "Runs per stage and computer"): 34 friction runs (12 of them are the mesh test of the high resolution, D15) and 8 friction-free runs on fine and extra-fine meshes. The friction meshes grown from the fine skin have never been built, so their memory and time are not known. More only if Stage 2B fails somewhere (see "Swap" below). Their time on AWS is not measured yet. Check AWS's price page for today's prices.

**Warning:** the mesh rule is not final (decision D16 in [docs/16_Your_Decisions.md](../docs/16_Your_Decisions.md)). Sizes and memory above may change.

## Steps

1. Start the machine and connect to it.
2. Install the tools. On Amazon Linux:
   ```
   sudo dnf install -y docker git tmux && sudo systemctl start docker && sudo usermod -aG docker $USER
   ```
   Log out and back in.
3. Get the project and set it up. The setup checks every download against its fingerprint and stops if one does not match. Its last line must be `READY`.
   ```
   git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project && sh aws/setup.sh
   ```
4. **Stage 0 and 0B (setup checks).** Do not go on until 0B prints `SETUP VERIFIED`. The list is saved in `results/verification/aws.csv`. Then copy the results to the PC and run `sh pc/run_stage.sh check 0B` there: the PC and AWS must give the same ONERA lift and drag, each within 0.5%.
   ```
   sh aws/run_stage.sh 0
   sh aws/run_stage.sh 0B
   ```
5. Run the AWS part of one stage at a time, **only after the PC has passed the stage before it**:
   ```
   sh aws/run_stage.sh 1
   ```
   The AWS stages are 0, 0B, 1, 2, 2B and 5. Stage 5 needs the files `config/wing_shape.json`, `config/mounting_point.json` and `config/winning_wing.json` from the PC first. To keep a stage running after you disconnect, start it inside `tmux`.
6. Pack the results (only AWS's own runs, so nothing on the PC is overwritten), copy the file to the project folder on the PC, and unpack it there (`tar -xzf from_aws.tgz`). Then run the check for that stage on the PC (`sh pc/run_stage.sh check 1`, and so on).
   ```
   sh aws/box.sh python scripts/pack_results.py
   ```
   - To save money while a long stage runs unattended: `STOP_WHEN_DONE=1 sh aws/run_stage.sh 2B`. It packs the results and shuts the machine down by itself. Start the machine again to copy `from_aws.tgz`.
7. **Terminate the machine.** Then check the console to make sure nothing is still running.

## Spending less

| Way | Saving | Risk |
|---|---|---|
| `STOP_WHEN_DONE=1` | No paying for an idle machine | None |
| Spot machines (choose "Spot" when starting the machine) | Often much cheaper. Check AWS's price page | AWS may stop the machine. Safe here: finished runs are skipped when the stage is repeated, and a stopped run starts over |
| Compare `c7i` and `c7a` in step 4 | Pick the one with the lower price × time for the small test | None |
| Friction runs one at a time on all processors, fine friction-free runs several at a time | Already set in `aws/run_stage.sh` | None |

The scripts stay in Python, so they can be read and checked by hand.

## Swap: only if the low resolution fails Stage 2B

On the PC, `python scripts/swap_speed.py --accept` writes `config/high_resolution.json` and `runs/planned/swap_runs.csv`. Copy both to AWS. Then:

| What failed | Run on AWS |
|---|---|
| Aspect ratio 1 or 20 | `sh aws/run_stage.sh 2BX` (1 run each) |
| A speed | After Stage 3, `sh aws/run_stage.sh 4H`: about 17 runs per speed, 51 near Mach 1.05 |

## Changing the experiment

| To change | Edit | Then |
|---|---|---|
| Speeds, sweeps, angles, wing designs, mesh targets | `config/experiment.json` | `python scripts/experiment_matrix.py` |
| Wing area, pivot place, gap, cell sizes | `config/design.json` | Delete the old meshes and the affected folders in `results/runs` |
| Friction mesh | `config/friction_mesh.json` | Delete the friction meshes |
| Solver settings | `config/su2_rans_template.cfg` or `config/su2_euler_template.cfg` | Delete `results/runs` |

Finished runs are skipped only if their settings file is exactly the same, so a changed setting is never mixed with old results.

**Do not edit files in `config` or `scripts` while a stage is running.**

## If something goes wrong

| Message | Meaning |
|---|---|
| `NOT_CONVERGED` | SU2 stopped without meeting the finishing rule (document 12). The result is not used |
| `CRASHED` | SU2 stopped with an error. Read `results/runs/<run>/run.log`. If memory ran out, rent more memory or run fewer at a time |
| `INTAKE_WRONG` | The air at the engine fan face is not within 0.05 of Mach 0.40. The result is not used |
| `NOT_SYMMETRIC` | The original C608 is pushed sideways by more than 1% of its lift in straight air. Something is wrong with the mesh or the settings. The result is not used |
| `MESH FAILED ITS CHECKS` | Read `meshes/<name>.json` and `meshes/<name>.log` |
