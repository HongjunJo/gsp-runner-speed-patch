"""Check Unity reports against the recorded runner speed experiment outcomes."""
import argparse
import json
import math
from pathlib import Path


MODEL_SHA = "ec25949a2bb774e66fed8fba58bfe60d90705b154b075aa9ebaada78c69dd0a4"
BASELINE = dict(Speed=6, ObstacleSpacing=8, FinishDistance=150, JumpVelocity=9,
                Gravity=25, PlayerWidth=0.6, PlayerHeight=1)
PATCH = dict(BASELINE, Speed=7)
# 충돌 장애물 인덱스는 Unity 보고서처럼 0부터 시작합니다.
COLLISIONS = {
    40015: (144.3249494408158, 17),
    40061: (40.499643185548194, 4),
    40105: (143.7037384955196, 17),
    40124: (144.9233843253148, 17),
    40197: (148.50581740326194, 17),
}


def verify(path, first_seed):
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    seeds = list(range(first_seed, first_seed + 100))
    expected = {"contract": "runner-v1", "status": "completed", "policyKind": "Policy",
                "deterministicInference": True, "modelSha256": MODEL_SHA, "baseline": BASELINE,
                "patch": PATCH, "requestedTrials": 200, "seeds": seeds}
    for field, value in expected.items():
        if report.get(field) != value:
            raise ValueError(f"{path}: unexpected {field}")

    schedule = {(seed, condition) for seed in seeds for condition in ("baseline", "patch")}
    for trial in report["trials"]:
        seed, condition = trial["seed"], trial["condition"]
        pair = (seed, condition)
        if pair not in schedule:
            raise ValueError(f"{path}: unexpected or duplicate trial {pair}")
        schedule.remove(pair)
        reason, distance, obstacle = "Completed", 150, -1
        if condition == "baseline" and seed in COLLISIONS:
            reason = "Collision"
            distance, obstacle = COLLISIONS[seed]
        speed = BASELINE["Speed"] if condition == "baseline" else PATCH["Speed"]
        if ((trial["reason"], trial["collisionObstacleIndex"], trial["speed"], trial["spacing"])
                != (reason, obstacle, speed, BASELINE["ObstacleSpacing"])
                or not math.isclose(trial["distance"], distance, rel_tol=0, abs_tol=1e-6)):
            raise ValueError(f"{path}: outcome differs at Seed {seed}, {condition}: {trial}")
    if schedule:
        raise ValueError(f"{path}: missing {len(schedule)} trials")
    print(f"Seed {seeds[0]}-{seeds[-1]}: all 200 trials match the reference.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first_report", type=Path)
    parser.add_argument("replication_report", type=Path)
    args = parser.parse_args()
    try:
        verify(args.first_report, 40000)
        verify(args.replication_report, 40100)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")
