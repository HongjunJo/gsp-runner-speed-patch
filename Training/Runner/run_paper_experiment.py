"""Replay the three final-obstacle conditions on identical courses."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

import numpy as np
import onnx
from onnx.reference import ReferenceEvaluator


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODEL_DIR = ROOT / "Assets/Runner/ResearchBaseline"
EXPECTED_MODELS = {
    "original": ("Runner_v1-original.onnx",
                 "178ef403cb9d9dd1851edcc7145e96b9e18c1c8e3c004b5db386eebdc5be572b"),
    "refined": ("Runner_v1-refined.onnx",
                "ec25949a2bb774e66fed8fba58bfe60d90705b154b075aa9ebaada78c69dd0a4"),
}
CONDITIONS = ("original", "rule", "refined")
COUNT = 100


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_model(path, expected_sha):
    contents = path.read_bytes()
    if hashlib.sha256(contents).hexdigest() != expected_sha:
        raise ValueError(f"{path.name} does not match its published SHA-256.")
    model = onnx.load_model_from_string(contents)
    onnx.checker.check_model(model)
    deterministic = onnx.utils.Extractor(model).extract_model(
        ["obs_0", "action_masks"], ["deterministic_discrete_actions"])
    return ReferenceEvaluator(deterministic)


def build_harness(build):
    project = HERE / "OfflineRollout/OfflineRollout.csproj"
    nuget = build / "NuGet.Config"
    nuget.write_text("<configuration><packageSources><clear /></packageSources></configuration>",
                     encoding="utf-8")
    intermediate = f"-p:BaseIntermediateOutputPath={build / 'obj'}/"
    env = dict(os.environ, APPDATA=str(build), DOTNET_CLI_HOME=str(build),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")
    subprocess.run(["dotnet", "restore", str(project), "--configfile", str(nuget), intermediate],
                   env=env, check=True)
    subprocess.run(["dotnet", "build", str(project), "-c", "Release", "-o", str(build),
                    "--no-restore", "--nologo", intermediate], env=env, check=True)
    return build / "OfflineRollout.dll"


def rollout(harness, seeds, model, intervenes=False, speed=6):
    with subprocess.Popen(
        ["dotnet", str(harness), str(seeds[0]), str(len(seeds)), "--paper", str(speed)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
    ) as process:
        try:
            for line in process.stdout:
                rows = json.loads(line)
                if len(rows) != len(seeds):
                    raise RuntimeError("Harness returned an unexpected number of courses.")
                if rows[0] is not None and "reason" in rows[0]:
                    if process.wait(timeout=5) or [row["seed"] for row in rows] != seeds:
                        raise RuntimeError("Incomplete course results.")
                    return rows

                actions = [0] * len(rows)
                policy_rows = []
                for index, state in enumerate(rows):
                    if state is None:
                        continue
                    if intervenes and state["finalObstacle"]:
                        actions[index] = int(state["safeJump"])
                    else:
                        policy_rows.append(index)
                if policy_rows:
                    observations = np.asarray([rows[i]["observation"] for i in policy_rows],
                                              dtype=np.float32)
                    masks = np.ones((len(policy_rows), 2), dtype=np.float32)
                    selected = model.run(None, {"obs_0": observations, "action_masks": masks})[0]
                    selected = selected.reshape(-1).tolist()
                    if len(selected) != len(policy_rows) or any(a not in (0, 1) for a in selected):
                        raise RuntimeError("Unexpected deterministic model actions.")
                    for index, action in zip(policy_rows, selected):
                        actions[index] = action
                process.stdin.write(json.dumps(actions) + "\n")
                process.stdin.flush()
        finally:
            if process.poll() is None:
                process.kill()
    raise RuntimeError("Harness ended before all courses produced results.")


def trial_row(condition, trial, reference):
    if trial["reason"] not in ("Completed", "Collision"):
        raise RuntimeError(f"Unexpected terminal reason for seed {trial['seed']}.")
    if trial["course"] != reference["course"] or trial["settings"] != reference["settings"]:
        raise RuntimeError(f"Unpaired course geometry or settings for seed {trial['seed']}.")
    return {
        "condition": condition,
        "seed": trial["seed"],
        "completed": str(trial["reason"] == "Completed").lower(),
        "obstacles_cleared": trial["cleared"],
        "collision_obstacle": trial["collisionObstacle"],
        "total_obstacles": trial["totalObstacles"],
        "distance": trial["distance"],
        "last_jump_timing": trial["timing"],
        "prefix_matches_original": str(trial["earlyJumps"] == reference["earlyJumps"]).lower(),
        "reached_final_obstacle": str(trial["reachedFinalObstacle"]).lower(),
        "last_jump_seconds": trial["jumpTime"],
        "safe_window_start_seconds": trial["earliest"],
        "safe_window_end_seconds": trial["latest"],
        "game_time_seconds": trial["gameTime"],
    }


def summarize(rows):
    return {
        "trials": len(rows),
        "completions": sum(row["completed"] == "true" for row in rows),
        "reachedFinalObstacle": sum(row["reached_final_obstacle"] == "true" for row in rows),
        "matchingEarlyJumpTraces": sum(row["prefix_matches_original"] == "true" for row in rows),
        "medianDistance": statistics.median(row["distance"] for row in rows),
        "lastJumpTiming": dict(Counter(row["last_jump_timing"] for row in rows)),
    }


def write_results(output, results):
    original = results["original"]
    rows_by_condition = {}
    with (output / "decisions.jsonl").open("x", encoding="utf-8") as traces:
        for condition, trials in results.items():
            rows_by_condition[condition] = []
            for trial, reference in zip(trials, original):
                rows_by_condition[condition].append(trial_row(condition, trial, reference))
                decisions = trial["decisions"]
                for record in decisions:
                    record["controller"] = (
                        "rule" if condition == "rule" and record["finalObstacle"] else
                        "refined" if condition == "refined" and record["finalObstacle"] else "original"
                    )
                traces.write(json.dumps({
                    "condition": condition, "seed": trial["seed"],
                    "decisions": decisions, "earlyJumpTicks": trial["earlyJumps"],
                    "lastJumpTicks": trial["lastJumps"], "course": trial["course"],
                }, separators=(",", ":")) + "\n")
    rows = [row for condition in CONDITIONS for row in rows_by_condition[condition]]
    with (output / "trials.csv").open("x", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return {condition: summarize(rows_by_condition[condition]) for condition in CONDITIONS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new result directory")
    parser.add_argument("--selection-regression", action="store_true",
                        help="use the historical validation seeds 20000 to 20099")
    args = parser.parse_args()

    model_hashes = {condition: expected for condition, (_, expected) in EXPECTED_MODELS.items()}
    models = {condition: load_model(MODEL_DIR / name, expected)
              for condition, (name, expected) in EXPECTED_MODELS.items()}
    start = 20000 if args.selection_regression else 50000
    seeds = list(range(start, start + COUNT))
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    with tempfile.TemporaryDirectory(prefix="runner-paper-build-") as build:
        harness = build_harness(Path(build))
        for condition in CONDITIONS:
            print(f"Replaying {condition} on {len(seeds)} courses", flush=True)
            key = "original" if condition == "rule" else condition
            results[condition] = rollout(harness, seeds, models[key], intervenes=condition == "rule")
    summaries = write_results(output, results)
    subprocess.run([sys.executable, str(HERE / "plot_paper_experiment.py"), str(output / "trials.csv")],
                   check=True)
    first_trial = results["original"][0]
    metadata = {
        "schema": "runner-paper-final-obstacle-v1",
        "contract": "runner-v1",
        "status": "completed",
        "createdUtc": datetime.now(timezone.utc).isoformat(),
        "cohort": "historical_validation" if args.selection_regression else "paper",
        "seeds": seeds,
        "settings": first_trial["settings"],
        "tickSeconds": first_trial["tickSeconds"],
        "decisionTicks": first_trial["decisionTicks"],
        "modelSha256": model_hashes,
        "sourceSha256": {
            str(path.relative_to(ROOT)).replace(os.sep, "/"): sha256(path)
            for path in sorted([
                HERE / "OfflineRollout/Program.cs", HERE / "OfflineRollout/OfflineRollout.csproj",
                HERE / "run_paper_experiment.py", HERE / "plot_paper_experiment.py",
                *(ROOT / "Assets/Runner/Runtime/Core").glob("*.cs"),
            ])
        },
        "inference": {"backend": "ONNX ReferenceEvaluator", "onnx": onnx.__version__,
                      "numpy": np.__version__},
        "gate": "The last obstacle is the next obstacle.",
        "timing": "First applied jump while last obstacle is next; strict safe window with 1e-8 s margin.",
        "summaries": summaries,
    }
    (output / "experiment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "summaries": summaries}, indent=2), flush=True)


if __name__ == "__main__":
    main()
