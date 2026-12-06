"""Prospective fixed-policy replication; see Plan/Runner/speed-holdout-61000.md."""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
import json
import math
from pathlib import Path

from run_paper_experiment import EXPECTED_MODELS, MODEL_DIR, load_model, rollout


def evaluate(start, model, harness, traces):
    runs = {}
    for speed in (7, 8):
        trials = rollout(harness, list(range(start, start + 200)), model, speed=speed)
        for row in trials:
            jumps = sorted(row["earlyJumps"] + row["lastJumps"])
            record = dict(seed=row["seed"], speed=speed, reason=row["reason"], jumps=jumps,
                          course=row["course"], collision=row["collisionObstacle"], settings=row["settings"])
            traces.write(json.dumps(record, separators=(",", ":")) + "\n")
            runs[row["seed"], speed] = record
    results = []
    for seed in range(start, start + 200):
        old, new = (runs[seed, v] for v in (7, 8))
        if old["course"] != new["course"]:
            raise ValueError("Course mismatch")
        if any(r["reason"] != "Completed" for r in (old, new)):
            continue
        for obstacle in old["course"]:
            actions = []
            for run in (old, new):
                v = run["speed"]
                enter = (obstacle["X"] - .3)/v
                leave = (obstacle["X"] + obstacle["Width"] + .3)/v
                root = math.sqrt(81 - 50*obstacle["Height"])
                jumps = [tick*.02 for tick in run["jumps"]]
                i = bisect_right(jumps, enter)-1
                if i < 0:
                    raise ValueError("Missing applied jump")
                actions.append((jumps[i], leave-(9+root)/25, enter-(9-root)/25))
            j, l, h = actions[0]
            k, lo, hi = actions[1]
            a = min(j-l,h-j)*1000
            b = min(j*7/8-lo,hi-j*7/8)*1000
            c = min(k-lo,hi-k)*1000
            if min(a,c) <= 0:
                raise ValueError("Jump does not match completed course")
            results.append((seed, obstacle["Index"]+1, a,b,c))
    return runs,results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("harness",type=Path)
    parser.add_argument("original_csv",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    name,sha = EXPECTED_MODELS["refined"]
    model = load_model(MODEL_DIR/name,sha)
    with args.original_csv.open() as stream:
        reference = {(int(r["seed"]),int(r["obstacle"])):tuple(float(r[key]) for key in ("A_ms","B_ms","C_ms"))
                     for r in csv.DictReader(stream)}
    for start in (40000,61000):
        with (args.output/f"episodes-{start}.jsonl").open("x") as trace:
            trials,rows = evaluate(start, model, args.harness, trace)
        if start == 40000:
            if len(reference)!=len(rows) or any(abs(x-y)>1e-7 for s,i,*m in rows for x,y in zip(m, reference[s,i])):
                raise ValueError("Original Unity margin parity check failed")
        with (args.output/f"obstacles-{start}.csv").open("x",newline="") as out:
            writer=csv.writer(out)
            writer.writerow(("seed","obstacle","A_ms","B_ms","C_ms"))
            writer.writerows(rows)
        hits=Counter(s for s,i,a,b,c in rows if (b>a)!=(c>a))
        summary=dict(start=start,modelSHA256=sha,completed={v:sum(r["reason"]=="Completed" for (s,k),r in trials.items() if k==v) for v in (7,8)},
                     paired=len(set(s for s,*_ in rows)),obstacles=len(rows),disagreements=sum(hits.values()),
                     courses_with_disagreement=len(hits),ties=sum(b==a or c==a for _,__,a,b,c in rows),
                     discordant_physical_increase=sum(b>a and c<=a for _,__,a,b,c in rows))
        (args.output/f"summary-{start}.json").write_text(json.dumps(summary,indent=2))
        print(summary,flush=True)


if __name__=="__main__":
    main()
