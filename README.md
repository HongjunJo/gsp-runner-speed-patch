# 러너 게임의 속도 패치와 점프 타이밍 — 재현 자료

논문 「고정 AI로 분석한 러너 게임의 속도 패치와 점프 타이밍」에 실린 숫자, 표, 그림을 누구나 다시 만들어 확인할 수 있도록 실험 기록, 학습을 마친 AI, 분석 코드를 모은 저장소다.

논문은 2D 러너 게임에서 이동 속도를 6, 7, 8로 바꿨을 때 AI 플레이어의 점프가 어떻게 달라지는지를 장애물 단위로 분석한다. 이 저장소로 할 수 있는 일은 세 가지다.

1. 논문의 숫자가 공개한 기록에서 그대로 나오는지 확인한다.
2. 논문의 그림(Fig. 4~8)을 다시 그린다.
3. 같은 AI를 같은 코스에서 다시 달리게 해, 기록 자체가 다시 만들어지는지 확인한다.

## 1분 만에 확인하기

Python만 설치되어 있으면 된다. 추가로 설치할 것은 없다. 저장소를 내려받은 폴더에서 다음을 실행한다.

~~~powershell
python Training/Runner/paper_numbers.py
~~~

논문 본문과 표의 숫자 48개를 공개 기록에서 다시 계산해 논문 값과 나란히 보여 준다. 출력은 다음과 같은 모양이며, 마지막 줄에 "모든 값이 논문과 일치합니다."가 나오면 성공이다.

~~~
== 4.4절: 계산한 여유(B)와 실제 여유(C)를 A와 비교 (속도 7 -> 8) ==
  일치  짝지은 장애물 수: 3616   (논문 4.4절: 3616)
  일치  계산과 실제가 어긋난 장애물: 1243 (34.38%)   (논문 4.4절: 1243 (34.38%))
~~~

## 검증 단계

아래로 갈수록 준비할 것이 많고, 확인하는 범위가 넓다. 필요한 단계까지만 하면 된다.

| 단계 | 무엇을 확인하나 | 필요한 것 | 걸리는 시간 |
|---|---|---|---|
| 1 | 논문의 숫자가 기록에서 나오는가 | Python | 수 초 |
| 2 | 논문의 그림이 기록에서 나오는가 | Python, matplotlib | 수 초 |
| 3 | 파일이 원본 그대로인가, 장애물별 계산이 Unity 원기록에서 다시 나오는가 | Python 3.10, Pillow, Windows | 1분 안팎 |
| 4 | 고정 AI를 다시 달리게 해도 같은 기록이 나오는가 | 3단계 + .NET 10 SDK | 수 분 |

### 1단계: 숫자 확인

위의 "1분 만에 확인하기"와 같다.

### 2단계: 그림 다시 그리기

~~~powershell
python -m pip install matplotlib
python Training/Runner/plot_paper_figures.py figures
~~~

`figures` 폴더에 `fig4.png`~`fig8.png`가 만들어지며, 논문의 Fig. 4~8과 같은 그림이다. 그리기 전에 값이 논문과 같은지 먼저 확인하고, 다르면 그리지 않고 멈춘다. 한글 글꼴은 Windows의 맑은 고딕을 쓴다. Fig. 1~3은 개념을 설명하는 그림이라 자료에서 만들지 않는다.

### 3단계: 원기록에서 다시 집계하기

~~~powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==12.3.0
.\.venv\Scripts\python.exe reproduce.py result-recorded
~~~

이 명령은 다음을 차례로 한다. 어느 하나라도 어긋나면 오류를 내고 멈춘다.

1. `sha256.json`에 적힌 값으로 모든 입력 파일이 원본 그대로인지 확인한다.
2. Unity에서 기록한 판별 결과(`data/*.json`, `data/unity`)에서 장애물별 점프 여유와 A, B, C를 다시 계산하고, 보관된 `data/reference/jumps.csv`, `decomposition.csv`와 한 줄씩 비교한다.
3. 새 코스 재검증 기록(`data/replication`)의 집계를 다시 계산해 보관된 값과 비교한다.

성공하면 화면 끝에 다음이 나온다.

~~~
40000: 1243/3616 = 34.38%
61000: 1310/3605 = 36.34%
Verified original jump rows, counts, course summaries and direction analysis.
~~~

그 위에 나오는 `('policy', 7) 200 69.06 {3: 1384, 4: 2199, 5: 33}` 같은 줄은 (플레이어, 속도), 완주한 코스 수, 코스별 최소 점프 여유의 중앙값(밀리초), 입력 기회별 장애물 수를 뜻한다. policy는 고정 AI, rule은 규칙 봇이다.

결과 폴더(`result-recorded`)에는 다시 계산한 `jumps.csv`, `decomposition.csv`, `replication` 폴더와 분석 과정에서 쓴 초기 그림이 들어간다. 이 초기 그림은 논문에 실린 그림이 아니다(논문 그림은 2단계). 결과 폴더 이름은 실행할 때마다 새 이름이어야 한다.

### 4단계: 고정 AI를 다시 달리게 하기

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r Training/Runner/paper-requirements.txt
.\.venv\Scripts\python.exe reproduce.py result-fresh --rollout
~~~

Unity 없이 같은 게임 코드를 실행하는 오프라인 실행기(`Training/Runner/OfflineRollout`)를 빌드하고, 고정 AI(`Runner_v1-refined.onnx`)가 기존 코스 200개와 새 코스 200개를 속도 7과 8에서 다시 달리게 한다(모두 800판). 새로 나온 점프 기록과 집계가 보관된 기록과 같은지 확인한다. AI를 다시 학습시키지는 않는다.

## 논문의 결과가 어느 파일에서 나오는가

| 논문 | 내용 | 자료 파일 | 볼 열 또는 항목 |
|---|---|---|---|
| Table 3, 4.1절 | 속도별 완주 수, 점프 여유의 중앙값과 최솟값 | `data/6-7-original.json`, `6-7-replication.json`, `6-8.json`, `data/reference/jumps.csv` | trials의 reason, jumps.csv의 margin_ms |
| 4.2절, Fig. 4(a) | 속도 6에서 충돌한 다섯 코스 | 위 json 세 개, `data/unity/<시드>-6` | reason, collisionObstacleIndex |
| 4.3절, Fig. 4(b)(c) | 코스별 최소 점프 여유의 비교 | `data/reference/jumps.csv` | tester=policy, speed 7과 8의 margin_ms |
| 4.4절, Fig. 5 | 계산한 여유와 실제 여유(A, B, C) | `data/reference/decomposition.csv` | A_ms, B_ms, C_ms |
| 4.5절, Fig. 6 | 입력 기회 | `data/reference/jumps.csv` | opportunities |
| 4.6절, 4.7절, Fig. 7 | 규칙 봇과의 비교 | `data/reference/rule-speed.jsonl`, `jumps.csv` | tester=rule |
| 5.2절 | 새 코스 재검증 | `data/replication/obstacles-61000.csv`, `summary-61000.json` | A_ms, B_ms, C_ms, disagreements |
| 5.3절, Fig. 8 | 점프 시작 위치가 옮겨 간 방향 | `data/replication/episodes-*.jsonl`, `obstacles-*.csv` | jumps, course |
| 5.1절 | 재검증 전에 정해 둔 조건 | `Plan/Runner/speed-holdout-61000.md` | |
| 3.1절, 3.3절 | 게임 규칙과 허용 구간 계산 | `Assets/Runner/Runtime/Core/*.cs` | |

표의 값을 직접 계산하는 방법은 `Training/Runner/paper_numbers.py`에 항목별로 들어 있다.

## 폴더 구성

| 위치 | 내용 |
|---|---|
| `Assets/Runner/Runtime/Core` | 게임의 코스 생성, 움직임, 충돌, 규칙 봇을 계산하는 C# 코드 |
| `Assets/Runner/ResearchBaseline/Runner_v1-refined.onnx` | 학습을 마친 뒤 고정한 AI(고정 AI) |
| `Training/Runner/paper_numbers.py` | 논문의 숫자를 다시 계산해 대조(1단계) |
| `Training/Runner/plot_paper_figures.py` | 논문의 Fig. 4~8을 다시 그림(2단계) |
| `reproduce.py` | 원기록에서 다시 집계(3단계), 고정 AI 재실행(4단계) |
| `Training/Runner/OfflineRollout` | Unity 없이 같은 게임 코드를 실행하는 오프라인 실행기 |
| `Training/Runner`의 나머지 | reproduce.py가 부르는 분석 코드 |
| `data` | 실험 기록과 장애물별 계산 결과 |
| `Plan/Runner/speed-holdout-61000.md` | 새 코스 재검증의 사전 계획 |
| `sha256.json` | 입력 파일이 원본 그대로인지 확인하는 값의 목록 |

Unity에서 여는 프로젝트 전체는 들어 있지 않다. 게임의 계산 코드와 오프라인 실행기로 논문의 실험을 다시 실행할 수 있다.

## 자료 파일 설명

- `data/6-7-original.json`, `6-7-replication.json`, `6-8.json`: Unity에서 고정 AI로 실행한 판의 목록이다. 같은 시드와 속도가 겹치는 속도 6의 판을 한 번만 세면 기존 코스 200개를 세 속도에서 달린 600판이다. trials의 각 항목에 시드(seed), 속도(speed), 종료 사유(reason), 충돌한 장애물 번호(collisionObstacleIndex, 0부터 셈)가 있다.
- `data/unity/<시드>-<속도>/manifest.json`: 그 판의 장애물 배치와 설정. `ticks.jsonl`은 점프가 실제로 시작된 순간만 뽑은 기록이다.
- `data/reference/jumps.csv`: 장애물 하나에 한 줄. 시드(seed), 속도(speed), 플레이어(tester: policy는 고정 AI, rule은 규칙 봇), 장애물 번호(obstacle), 점프 시작 시각(jump_s), 허용 구간의 양 끝(early_s, late_s), 점프 여유(margin_ms), 입력 기회(opportunities).
- `data/reference/decomposition.csv`: 속도 7과 8에서 짝지은 장애물 하나에 한 줄. A_ms는 속도 7에서 실제로 뛴 점프의 여유, B_ms는 같은 자리에서 속도 8로 뛴다고 가정해 계산한 여유, C_ms는 속도 8에서 실제로 뛴 점프의 여유다.
- `data/reference/rule-speed.jsonl`: 규칙 봇이 달린 판의 기록과 코스.
- `data/replication`: 오프라인 실행기로 실행한 기록. `episodes-*.jsonl`은 판별 점프 시작 tick과 코스, `obstacles-*.csv`는 장애물별 A, B, C, `summary-*.json`은 집계다. 40000은 기존 코스(시드 40000~40199), 61000은 새 코스(시드 61000~61199)다.
- 고정 AI 파일의 SHA-256은 ec25949a2bb774e66fed8fba58bfe60d90705b154b075aa9ebaada78c69dd0a4다.

## 논문과 파일에서 이름이 다른 것

코드와 자료의 이름은 실험 당시 그대로 두었다.

| 논문 | 코드와 자료 |
|---|---|
| 고정 AI | policy, agent |
| 규칙 봇 | rule, rule bot |
| 점프 시작 위치, 점프 시작 시각 | takeoff, jump_s |
| 점프 여유 | margin_ms |
| 입력 기회 | opportunities |
| 계산과 실제가 어긋난 장애물 | disagreements |
| 새 코스 | holdout, replication, 61000 |

## 문제가 생기면

- `Checksum mismatch: <파일>`: 그 파일이 원본과 다르다. 저장소를 다시 내려받는다. git으로 받았다면 줄바꿈이 바뀌지 않았는지 확인한다(이 저장소는 `.gitattributes`로 줄바꿈 변환을 끈다).
- `FileExistsError`: 결과 폴더가 이미 있다. 다른 이름을 준다.
- `cannot open resource`: 3단계의 초기 그림은 Windows의 Arial 글꼴을 쓴다. Windows에서 실행한다. 1단계와 2단계는 다른 운영체제에서도 실행된다.

## 출처

원본 개발 저장소의 커밋 84226304c81555aae3c8ca32f6ba22f7cdcb8331에서 논문에 사용한 파일만 추렸다.
