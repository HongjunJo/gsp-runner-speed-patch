"""Reproduce the paired speed analysis from comparison manifests and OfflineRollout --rule-speed JSONL."""
import argparse
import csv
import json
import math
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFont


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def chart(path, groups, labels, xlabel):
    width, height = 1120, 230 + 88 * len(groups)
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("arial.ttf", 27)
    peak = max(max(values) for _, values in groups) or 1
    colors = ["#2046AE", "#C24B00"]
    draw.text((260, 18), xlabel, font=font, fill="#171B24")
    for i, label in enumerate(labels):
        draw.text((260 + 330*i, 70), label, font=font, fill=colors[i])
    for i, (name, values) in enumerate(groups):
        y = 145 + 88*i
        draw.text((12, y), name, font=font, fill="#171B24")
        for j, value in enumerate(values):
            top = y + 32*j
            end = 260 + round(690 * value / peak)
            draw.rectangle((260, top, end, top + 18), fill=colors[j])
            if j == 1 and end > 280:
                draw.line((264, top+9, end-4, top+9), fill="white", width=2)
            draw.text((end + 9, top-8), f"{value:g}", font=font, fill=colors[j])
    image.save(path)


def analyze(indices, bot_file, live, out):
    out.mkdir(parents=True, exist_ok=True)
    bots = {}
    for line in bot_file.read_text(encoding="utf-8-sig").splitlines():
        row = json.loads(line)
        key = (row["seed"], row["speed"])
        if key in bots:
            raise ValueError(f"Duplicate rule episode {key}")
        bots[key] = row
    trials = {}
    hashes = set()
    for path in indices:
        doc = read(path)
        hashes.add(doc["modelSha256"])
        for trial in doc["trials"]:
            key = (trial["seed"], int(trial["speed"]))
            previous = trials.setdefault(key, trial)
            if any(previous[k] != trial[k] for k in ("reason", "distance", "collisionObstacleIndex")):
                raise ValueError(f"Inconsistent replicate {key}")
    expected = {(s, v) for s in range(40000, 40200) for v in (6, 7, 8)}
    if set(trials) != expected or set(bots) != expected or len(hashes) != 1:
        raise ValueError("Expected matched 200 courses, three speeds and one fixed model")
    margins = defaultdict(list)
    decisions = defaultdict(Counter)
    wins = Counter()
    paired = {}
    shapes = {}
    seed_minimum = {}
    with (out / "jumps.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("seed","speed","tester","obstacle","jump_s","early_s","late_s","margin_ms","opportunities"))
        for (seed, speed), trial in sorted(trials.items()):
            folder = live / Path(trial["recordingDirectory"].replace(chr(92), "/")).name
            manifest = read(folder / "manifest.json")
            course = [(o["x"], o["width"], o["height"]) for o in manifest["course"]]
            bot = bots[seed, speed]
            bot_course = [(o["x"], o["width"], o["height"]) for o in bot["course"]]
            if course != bot_course or shapes.setdefault(seed, course) != course:
                raise ValueError(f"Course mismatch: {seed}, {speed}")
            settings = manifest["settings"]
            dt = manifest["tickSeconds"]
            period = dt * manifest["decisionTicks"]
            velocity, gravity = settings["JumpVelocity"], settings["Gravity"]
            flight = 2 * velocity / gravity
            with (folder / "ticks.jsonl").open(encoding="utf-8-sig") as events:
                ticks = [r["tick"] for r in map(json.loads, events) if r["jumped"]]
            for tester, jump_ticks, result in (("policy", ticks, trial["reason"]), ("rule", bot["jumps"], bot["EndReason"])):
                wins[tester,speed] += int(result == "Completed")
                if result != "Completed":
                    continue  # Margins below describe complete runs only.
                jumps = [tick * dt for tick in jump_ticks]
                local = []
                for index, (x, width, height) in enumerate(course):
                    enter = (x - settings["PlayerWidth"]/2)/speed
                    leave = (x + width + settings["PlayerWidth"]/2)/speed
                    root = math.sqrt(velocity**2 - 2*gravity*height)
                    lo = leave - (velocity+root)/gravity
                    hi = enter - (velocity-root)/gravity
                    i = bisect_right(jumps, enter)-1
                    if i < 0:
                        raise ValueError("Missing jump on completed course")
                    j = jumps[i]
                    grounded = jumps[i-1] + flight if i else 0
                    slots = sum(lo < n*period < hi and n*period >= grounded-1e-9
                                for n in range(math.floor(lo/period), math.ceil(hi/period)+1))
                    margin = 1000*min(j-lo,hi-j)
                    if slots < 1 or margin <= 0:
                        raise ValueError("Windows disagree with completed trajectory")
                    decisions[tester,speed][slots] += 1
                    local.append(margin)
                    writer.writerow((seed,speed,tester,index+1,j,lo,hi,margin,slots))
                    if tester == "policy" and speed in (7,8):
                        paired[seed,index,speed] = (j,lo,hi,margin)
                margins[tester,speed].append(min(local))
                seed_minimum[seed,tester,speed] = min(local)
    signs = Counter()
    with (out/"decomposition.csv").open("w",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("seed","obstacle","A_ms","B_ms","C_ms","physics_ms","position_ms"))
        for (seed,i,v),(j,_,__,a) in paired.items():
            if v != 7:
                continue
            _,lo,hi,c = paired[seed,i,8]
            b = 1000*min(j*7/8-lo,hi-j*7/8)
            writer.writerow((seed,i+1,a,b,c,b-a,c-b))
            signs[b>a,c>a] += 1
    chart(out/"figure5.png", [(k,[signs[b,True],signs[b,False]]) for b,k in
          [(True,"B > A"),(False,"B <= A")]], ["C > A","C <= A"], "Matched obstacles (count)")
    chart(out/"figure6.png", [(f"{k} inputs",[decisions["policy",v][k] for v in (7,8)])
          for k in range(2,6)], ["Speed 7","Speed 8"], "Feasible decision points per obstacle (count)")
    chart(out/"figure7.png", [(f"Speed {v}",[round(median(margins[t,v]),2) for t in ("policy","rule")])
          for v in (6,7,8)], ["Fixed AI","Rule bot"], "Median course minimum margin (ms), completed runs")
    thresholds = (5, 10, 25, 50, 75, 100)
    for figure, tester in ((8, "policy"), (9, "rule")):
        chart(out/f"figure{figure}.png", [
            (f"< {limit} ms", [sum(value < limit for value in margins[tester, speed])
                               for speed in (7, 8)]) for limit in thresholds
        ], ["Speed 7", "Speed 8"], "Courses below margin threshold (of 200)")
    for key in sorted(wins):
        print(key, wins[key], round(median(margins[key]),2), dict(decisions[key]))
    print("physical gain, observed gain:", dict(signs))
    # Two independent columns of 25 courses keep the entire audit legible on four A4 sheets.
    for page in range(4):
        image = Image.new("RGB", (1920, 2370), "white")
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype("arial.ttf", 32)
        bold = ImageFont.truetype("arialbd.ttf", 32)
        for column in range(2):
            x = 24 + column*961
            offsets = [0, 145, 275, 405, 540, 686, 816]
            for col, value in zip(offsets, ("Seed","v6","AI 7","AI 8","Delta","Bot 7","Bot 8")):
                draw.text((x+col,25), value, font=bold, fill="#203E91")
            for row in range(25):
                seed = 40000 + 50*page + 25*column + row
                ai7, ai8, bot7, bot8 = [seed_minimum[seed,t,v] for t,v in
                                         (("policy",7),("policy",8),("rule",7),("rule",8))]
                trial = trials[seed,6]
                outcome = "OK" if trial["reason"] == "Completed" else f"#{trial['collisionObstacleIndex']+1}"
                values = (str(seed), outcome, f"{ai7:.1f}", f"{ai8:.1f}", f"{ai8-ai7:+.1f}",
                          f"{bot7:.1f}", f"{bot8:.1f}")
                y = 95 + 88*row
                if row % 2 == 0:
                    draw.rectangle((x-6,y-10,x+918,y+60), fill="#F2F2F2")
                for col, value in zip(offsets, values):
                    draw.text((x+col,y), value, font=font, fill="#191919")
        image.save(out/f"courses-{page+1}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparisons", type=Path, nargs="+", required=True)
    parser.add_argument("--rule", type=Path, required=True)
    parser.add_argument("--live", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    analyze(args.comparisons, args.rule, args.live, args.out)
