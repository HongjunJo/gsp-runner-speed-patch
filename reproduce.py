"""Rebuild the paper's speed experiment from its released data and code (Windows)."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SCRIPTS = ROOT / "Training/Runner"


def run(script, *args):
    subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], check=True)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def verify_files():
    manifest = read(ROOT / "sha256.json")
    for name, expected in manifest.items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Checksum mismatch: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new output directory")
    parser.add_argument("--rollout", action="store_true", help="build C# and rerun 800 policy episodes")
    args = parser.parse_args()
    verify_files()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    first,second,third=[DATA/(n+".json") for n in ("6-7-original","6-7-replication","6-8")]
    run("verify_speed_reproduction.py",first,second)
    bot=DATA/"reference/rule-speed.jsonl"
    run("analyze_speed_patch.py","--comparisons",first,second,third,"--rule",bot,"--live",DATA/"unity","--out",out)
    for name in ("decomposition.csv","jumps.csv"):
        if records(out/name) != records(DATA/"reference"/name):
            raise ValueError(f"Derived rows differ: {name}")
    shutil.copyfile(bot,out/"rule-speed.jsonl")
    run("plot_speed_diagnostics.py",out)
    result=out/"replication"
    if args.rollout:
        sys.path.insert(0,str(SCRIPTS))
        from run_paper_experiment import build_harness
        with tempfile.TemporaryDirectory() as build:
            harness=build_harness(Path(build))
            run("replicate_speed_patch.py",harness,out/"decomposition.csv",result)
    else:
        shutil.copytree(DATA/"replication",result)
    for start in (40000,61000):
        rows=records(result/f"obstacles-{start}.csv")
        saved=read(DATA/"replication"/f"summary-{start}.json")
        actual=read(result/f"summary-{start}.json")
        if actual!=saved:
            raise ValueError(f"Summary differs: {start}")
        if records(DATA/"replication"/f"obstacles-{start}.csv") != rows:
            raise ValueError(f"Obstacle records differ: {start}")
        discordant=sum((float(r["B_ms"])>float(r["A_ms"]))!=(float(r["C_ms"])>float(r["A_ms"])) for r in rows)
        if (len(rows),discordant)!=(saved["obstacles"],saved["disagreements"]):
            raise ValueError(f"Discordance count differs: {start}")
        print(f"{start}: {discordant}/{len(rows)} = {100*discordant/len(rows):.2f}%")
    run("audit_takeoff_direction.py",result)
    print("Verified original jump rows, counts, course summaries and direction analysis.")


if __name__=="__main__":
    main()

