"""Packs the results made on AWS into from_aws.tgz, in a way that can never overwrite a result of the PC.   python scripts/pack_results.py

  results/runs/<run ID>            only runs that the run list gives to AWS (their names never occur on the PC)
  results/aws_setup/runs/<run ID>  AWS's own copies of the setup runs, which the PC flies too under the same names
  results/aws_setup/meshes         AWS's mesh reports (each run also carries its own report in summary.json)
  results/verification/aws.csv     AWS's list of setup checks
Guards against: AWS's coarse setup runs and mesh reports replacing the PC's files of the same name (audit of 22 December)."""
import tarfile
from pathlib import Path
import run_list

ROOT = Path(__file__).resolve().parent.parent; aws = {r["run_id"] for r in run_list.rows() if r["computer"] == "AWS" and r["stage"] != "P"}; pick = []
for d in sorted((ROOT / "results/runs").glob("*")):
    if d.is_dir(): pick.append((d, f"results/runs/{d.name}" if d.name in aws else f"results/aws_setup/runs/{d.name}"))
pick += [(f, f"results/aws_setup/meshes/{f.name}") for f in sorted((ROOT / "meshes").glob("*.json"))]
pick += [(f, f"results/verification/{f.name}") for f in sorted((ROOT / "results/verification").glob("aws.csv*"))]
pick += [(ROOT / "results" / n, f"results/{n}") for n in ("versions_aws.txt",) if (ROOT / "results" / n).exists()]
part = ROOT / "from_aws.tgz.part"
with tarfile.open(part, "w:gz") as t:
    for source, name in pick: t.add(source, arcname=name)
part.replace(ROOT / "from_aws.tgz"); print(f"from_aws.tgz: {sum(n.startswith('results/runs/') for _, n in pick)} AWS runs, {sum(n.startswith('results/aws_setup/runs/') for _, n in pick)} setup runs")
