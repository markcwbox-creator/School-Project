"""Packs the results made on AWS into from_aws.tgz, in a way that can never overwrite a result of the PC.   python scripts/pack_results.py

  results/runs/<run ID>            only runs that the run list gives to AWS (their names never occur on the PC)
  results/aws_setup/runs/<run ID>  AWS's own copies of the setup runs, which the PC flies too under the same names
  results/aws_setup/meshes         AWS's mesh reports (each run also carries its own report in summary.json)
  results/verification/aws.csv     AWS's list of setup checks
On an extra computer (step 10):  python scripts/pack_results.py lab1   packs its PC-type runs the same way into from_lab1.tgz.
Guards against: AWS's coarse setup runs and mesh reports replacing the PC's files of the same name (audit of 22 December)."""
import sys, tarfile
from pathlib import Path
import run_list

ROOT = Path(__file__).resolve().parent.parent; NAME = sys.argv[1] if len(sys.argv) > 1 else "aws"; KIND = "AWS" if NAME == "aws" else "PC"
aws = {r["run_id"] for r in run_list.rows() if r["computer"] == KIND and r["stage"] != "P"} - ({"1_ONERA_M0.84_A+3.06_coarse"} if KIND == "PC" else set()); pick = []
for d in sorted((ROOT / "results/runs").glob("*")):
    if d.is_dir(): pick.append((d, f"results/runs/{d.name}" if d.name in aws else f"results/{NAME}_setup/runs/{d.name}"))
pick += [(f, f"results/{NAME}_setup/meshes/{f.name}") for f in sorted((ROOT / "meshes").glob("*.json"))]
pick += [(f, f"results/verification/{f.name}") for f in sorted((ROOT / "results/verification").glob(f"{NAME}.csv*"))]
pick += [(f, f"results/versions_{NAME}.txt") for f in [ROOT / "results/versions_aws.txt"] if f.exists()]      # aws/setup.sh writes this file on every Linux computer
part = ROOT / f"from_{NAME}.tgz.part"
with tarfile.open(part, "w:gz") as t:
    for source, name in pick: t.add(source, arcname=name)
part.replace(ROOT / f"from_{NAME}.tgz"); print(f"from_{NAME}.tgz: {sum(n.startswith('results/runs/') for _, n in pick)} {KIND} runs, {sum(n.startswith(f'results/{NAME}_setup/runs/') for _, n in pick)} setup runs")
