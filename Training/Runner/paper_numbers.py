"""논문 본문과 표에 나오는 숫자를 공개 자료에서 다시 계산해 논문 값과 나란히 출력한다.

사용법:  python Training/Runner/paper_numbers.py
추가 패키지가 필요 없다(Python 표준 라이브러리만 사용). 하나라도 다르면 마지막에 알려 주고 종료 코드 1로 끝난다.
"""
import csv, json, sys, statistics as st, collections as co
from bisect import bisect_right
from pathlib import Path

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
DATA = Path(__file__).resolve().parents[2] / "data"
bad = []

def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def load(p): return json.loads(Path(p).read_text(encoding="utf-8-sig"))
def lines(p): return [json.loads(x) for x in Path(p).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
def show(label, value, paper, where):
    ok = str(value) == str(paper)
    if not ok: bad.append(label)
    print(f"  {'일치' if ok else '다름'}  {label}: {value}   (논문 {where}: {paper})")
def head(t): print("\n== " + t + " ==")
f2 = lambda x: f"{x:.2f}"

# ---- 자료 읽기
trials = {}
for name in ("6-7-original.json", "6-7-replication.json", "6-8.json"):
    for t in load(DATA / name)["trials"]: trials[(t["seed"], int(t["speed"]))] = t
jumps = rows(DATA / "reference/jumps.csv")
def by(tester):
    out = co.defaultdict(lambda: co.defaultdict(list))
    for r in jumps:
        if r["tester"] == tester: out[int(r["speed"])][int(r["seed"])].append(r)
    return out
ai, bot = by("policy"), by("rule")
botruns = {(e["seed"], int(e["speed"])): e for e in lines(DATA / "reference/rule-speed.jsonl")}
dec = rows(DATA / "reference/decomposition.csv")

head("4.1절, Table 3: 고정 AI의 속도별 완주 결과 (기존 코스 200개)")
for v, (done_p, med_p, min_p) in {6: (195, "35.32", "0.26"), 7: (200, "69.06", "4.17"), 8: (200, "68.72", "10.83")}.items():
    done = {s for (s, sp), t in trials.items() if sp == v and t["reason"] == "Completed"}
    mins = [min(float(r["margin_ms"]) for r in ai[v][s]) for s in done]
    show(f"속도 {v} 완주 코스 수", len(done), done_p, "Table 3")
    show(f"속도 {v} 코스별 최소 점프 여유의 중앙값(ms)", f2(st.median(mins)), med_p, "Table 3")
    show(f"속도 {v} 코스별 최소 점프 여유의 최솟값(ms)", f2(min(mins)), min_p, "Table 3")

head("4.2절: 속도 6에서 충돌한 코스")
col = sorted((s, t["collisionObstacleIndex"] + 1) for (s, sp), t in trials.items() if sp == 6 and t["reason"] != "Completed")
show("충돌한 코스(시드, 몇 번째 장애물)", col, [(40015, 18), (40061, 5), (40105, 18), (40124, 18), (40197, 18)], "4.2절")
show("같은 코스의 속도 7 결과", sorted({trials[(s, 7)]["reason"] for s, _ in col}), ["Completed"], "4.2절")

head("4.3절: 속도 7과 8을 코스 단위로 비교")
m7 = {s: min(float(r["margin_ms"]) for r in rs) for s, rs in ai[7].items()}
m8 = {s: min(float(r["margin_ms"]) for r in rs) for s, rs in ai[8].items()}
diff = sorted(m8[s] - m7[s] for s in m7); q = st.quantiles(diff, n=4, method="inclusive")
show("최소 여유가 늘어난 코스 / 줄어든 코스", f"{sum(d > 0 for d in diff)} / {sum(d < 0 for d in diff)}", "91 / 109", "4.3절")
show("변화량의 중앙값(ms)", f2(st.median(diff)), "-4.30", "4.3절")
show("변화량의 범위(ms)", f"{f2(diff[0])} ~ {f2(diff[-1])}", "-73.43 ~ 86.85", "4.3절")
show("변화량의 가운데 50%(ms)", f"{f2(q[0])} ~ {f2(q[2])}", "-20.73 ~ 14.94", "4.3절")

head("4.4절: 계산한 여유(B)와 실제 여유(C)를 A와 비교 (속도 7 -> 8)")
c = co.Counter(); per = co.Counter()
for r in dec:
    a, b, cc = float(r["A_ms"]), float(r["B_ms"]), float(r["C_ms"]); c[(b > a, cc > a)] += 1; per[int(r["seed"])] += int((b > a) != (cc > a))
mis = c[True, False] + c[False, True]
show("짝지은 장애물 수", len(dec), 3616, "4.4절")
show("계산 늘어남·실제 늘어남 / 계산 늘어남·실제 줄어듦", f"{c[True, True]} / {c[True, False]}", "883 / 173", "Fig. 5(a)")
show("계산 줄어듦·실제 늘어남 / 계산 줄어듦·실제 줄어듦", f"{c[False, True]} / {c[False, False]}", "1070 / 1490", "Fig. 5(a)")
show("계산과 실제가 어긋난 장애물", f"{mis} ({100 * mis / len(dec):.2f}%)", "1243 (34.38%)", "4.4절")
show("코스 하나에 있는 어긋난 장애물 수(최소~최대, 중앙값)", f"{min(per.values())}~{max(per.values())}, {st.median(per.values()):g}", "2~11, 6", "4.4절")
neg = sorted((int(r["seed"]), int(r["obstacle"]), f2(float(r["A_ms"])), f2(float(r["B_ms"])), f2(float(r["C_ms"]))) for r in dec if float(r["B_ms"]) < 0)
show("B가 음수인 장애물(시드, 번호, A, B, C)", neg, [(40055, 16, "4.17", "-8.98", "91.02"), (40119, 17, "11.55", "-2.49", "47.51"), (40185, 15, "13.96", "-0.52", "99.48")], "4.4절")

head("4.5절: 입력 기회")
d7 = co.Counter(int(r["opportunities"]) for rs in ai[7].values() for r in rs); d8 = co.Counter(int(r["opportunities"]) for rs in ai[8].values() for r in rs)
show("속도 7에서 입력 기회별 장애물 수", dict(sorted(d7.items())), {3: 1384, 4: 2199, 5: 33}, "4.5절")
show("속도 8에서 입력 기회별 장애물 수", dict(sorted(d8.items())), {2: 1, 3: 990, 4: 2541, 5: 84}, "4.5절")
o8 = {(int(r["seed"]), int(r["obstacle"])): int(r["opportunities"]) for rs in ai[8].values() for r in rs}
pr = [(int(r["opportunities"]), o8[(int(r["seed"]), int(r["obstacle"]))]) for rs in ai[7].values() for r in rs]
show("변화 없음 / 늘어남 / 줄어듦", f"{sum(a == b for a, b in pr)} / {sum(b > a for a, b in pr)} / {sum(b < a for a, b in pr)}", "2134 / 962 / 520", "4.5절")

head("4.6절, 4.7절: 규칙 봇과의 비교")
for v, p in {6: "3.40", 7: "3.29", 8: "4.90"}.items():
    show(f"규칙 봇 속도 {v} 완주 코스 수", sum(e["EndReason"] == "Completed" for (s, sp), e in botruns.items() if sp == v), 200, "4.6절")
    show(f"규칙 봇 속도 {v} 코스별 최소 점프 여유의 중앙값(ms)", f2(st.median(min(float(r["margin_ms"]) for r in rs) for rs in bot[v].values())), p, "4.6절")
def below(d, v, t): return sum(min(float(r["margin_ms"]) for r in rs) < t for rs in d[v].values())
for t, pa, pb in ((10, "1 / 0", "187 / 160"), (25, "3 / 7", None), (50, "42 / 46", None)):
    show(f"고정 AI: 최소 여유가 {t}ms 미만인 코스 수(속도 7 / 8)", f"{below(ai, 7, t)} / {below(ai, 8, t)}", pa, "4.7절")
    if pb: show(f"규칙 봇: 최소 여유가 {t}ms 미만인 코스 수(속도 7 / 8)", f"{below(bot, 7, t)} / {below(bot, 8, t)}", pb, "4.7절")

head("V절: 새 코스(시드 61000~61199)에서의 재검증")
exp = {40000: dict(n=3616, mis="1243 (34.38%)", split="173 / 1070", per="2~11, 6", big="1069 (29.56%)", far="1070 / 0", other="123 / 50"),
       61000: dict(n=3605, mis="1310 (36.34%)", split="167 / 1143", per="2~12, 7", big="1135 (31.48%)", far="1143 / 0", other="123 / 44")}
for start, e in exp.items():
    name = "기존 코스" if start == 40000 else "새 코스"
    ob = rows(DATA / f"replication/obstacles-{start}.csv"); runs = {(r["seed"], r["speed"]): r for r in lines(DATA / f"replication/episodes-{start}.jsonl")}
    g = co.defaultdict(list); per = co.Counter(); big = 0
    for r in ob:
        seed, i = int(r["seed"]), int(r["obstacle"]) - 1; a, b, cc = float(r["A_ms"]), float(r["B_ms"]), float(r["C_ms"]); js = []
        for v in (7, 8):
            run = runs[seed, v]; o = run["course"][i]; ticks = [t * .02 for t in run["jumps"]]; js.append(ticks[bisect_right(ticks, (o["X"] - .3) / v) - 1])
        g[(b > a, cc > a)].append(8 * js[1] - 7 * js[0]); per[seed] += int((b > a) != (cc > a))
        big += int((b > a) != (cc > a) and abs(b - a) >= 5 and abs(cc - a) >= 5)
    mis = len(g[True, False]) + len(g[False, True]); far = lambda vs: sum(x < -1e-7 for x in vs); near = lambda vs: sum(x > 1e-7 for x in vs)
    show(f"{name}: 짝지은 장애물 수", len(ob), e["n"], "5.2절")
    show(f"{name}: 어긋난 장애물", f"{mis} ({100 * mis / len(ob):.2f}%)", e["mis"], "5.2절")
    show(f"{name}: 계산 늘어남·실제 줄어듦 / 계산 줄어듦·실제 늘어남", f"{len(g[True, False])} / {len(g[False, True])}", e["split"], "5.2절")
    show(f"{name}: 코스 하나에 있는 어긋난 장애물 수(최소~최대, 중앙값)", f"{min(per.values())}~{max(per.values())}, {st.median(per.values()):g}", e["per"], "5.2절")
    show(f"{name}: 두 변화가 모두 5ms 이상인 어긋난 장애물", f"{big} ({100 * big / len(ob):.2f}%)", e["big"], "5.2절")
    show(f"{name}: 계산 줄어듦·실제 늘어남에서 더 먼 곳 / 더 가까운 곳", f"{far(g[False, True])} / {near(g[False, True])}", e["far"], "5.3절")
    show(f"{name}: 계산 늘어남·실제 줄어듦에서 더 가까운 곳 / 더 먼 곳", f"{near(g[True, False])} / {far(g[True, False])}", e["other"], "5.3절")

print("\n모든 값이 논문과 일치합니다." if not bad else f"\n논문과 다른 값 {len(bad)}개: " + "; ".join(bad))
sys.exit(1 if bad else 0)
