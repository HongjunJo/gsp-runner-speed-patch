# 러너 게임의 속도 패치와 점프 타이밍 — 재현 자료

논문 「고정 에이전트로 분석한 러너 게임의 속도 패치와 점프 타이밍」의 실험 기록, 고정 AI, 분석 코드를 모은 저장소다. 원본 개발 저장소(GSP)의 커밋 84226304c81555aae3c8ca32f6ba22f7cdcb8331에서 논문에 사용한 파일만 추렸다. 저장소를 내려받은 뒤 reproduce.py가 있는 위치에서 실행한다.

## 들어 있는 것

| 위치 | 내용 |
|---|---|
| Assets/Runner/Runtime/Core | 게임의 코스 생성, 움직임, 충돌, 규칙 봇을 계산하는 C# 코드 |
| Assets/Runner/ResearchBaseline/Runner_v1-refined.onnx | 학습을 마친 뒤 고정한 AI(고정 AI) |
| Training/Runner/OfflineRollout | Unity 없이 같은 게임 코드를 실행하는 오프라인 실행기 |
| Training/Runner | 분석 코드와 그림 코드 |
| data | 실험 기록과 장애물별 계산 결과 |
| Plan/Runner/speed-holdout-61000.md | 새 코스 재검증을 실행하기 전에 정해 둔 시드 범위와 확인 항목 |
| reproduce.py | 전체 집계를 다시 실행하는 스크립트 |
| sha256.json | 입력 파일의 SHA-256 목록 |

## Windows에서 실행

Python 3.10과 Windows Arial 글꼴을 사용한다. 고정 AI를 오프라인 실행기로 다시 달리게 하려면 .NET 10 SDK도 필요하다. 아래 명령은 새 가상환경을 사용하며, 결과 폴더는 매번 새 이름이어야 한다.

~~~powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==12.3.0
.\.venv\Scripts\python.exe reproduce.py result-recorded
~~~

위 명령은 모든 입력 파일의 SHA-256을 확인한 뒤, 보관된 Unity 기록에서 속도 6, 7, 8의 비교를 다시 집계한다. 새 코스는 보관한 실행 기록과 장애물별 계산 파일을 사용한다.

다음 명령은 기존 코스 200개와 새 코스 200개를 속도 7과 8에서 고정 AI로 다시 달리게 하고(모두 800판), 점프 여유와 집계값을 보관된 기록과 대조한다. AI를 다시 학습시킬 필요는 없다.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r Training/Runner/paper-requirements.txt
.\.venv\Scripts\python.exe reproduce.py result-fresh --rollout
~~~

## 논문의 그림 다시 그리기

논문의 Fig. 4~8은 다음 명령으로 다시 그린다. matplotlib이 필요하고, 한글 글꼴은 Windows의 맑은 고딕을 사용한다. 그리기 전에 자료에서 계산한 값이 논문 본문의 숫자와 같은지 먼저 확인하며, 다르면 중단한다.

~~~powershell
.\.venv\Scripts\python.exe -m pip install matplotlib
.\.venv\Scripts\python.exe Training/Runner/plot_paper_figures.py figures
~~~

reproduce.py가 result-* 폴더에 만드는 그림은 분석 과정에서 쓴 초기 그림이며, 논문에 실린 그림과 모양과 번호가 다르다.

## 자료 설명

- data/6-7-original.json, 6-7-replication.json, 6-8.json은 Unity에서 고정 AI로 실행한 판의 목록이다. 같은 시드와 속도가 겹치는 속도 6의 판을 한 번만 세면 기존 코스 200개를 세 속도에서 달린 600판이다. 컴퓨터마다 다른 절대 경로는 상대 이름으로 바꾸었다.
- data/unity/<시드>-<속도>/manifest.json에는 그 판의 장애물 배치와 설정이 있다. ticks.jsonl은 Unity 기록에서 점프가 실제로 시작된 순간의 tick과 jumped만 뽑은 것이며, 모든 프레임의 기록은 들어 있지 않다. 완주와 충돌은 모든 판에서 세고, 점프 여유는 완주한 판에서만 집계한다.
- data/reference/rule-speed.jsonl은 규칙 봇의 기록이다. jumps.csv에는 시드, 속도, 플레이어(tester 열: policy는 고정 AI, rule은 규칙 봇), 장애물 번호, 점프 시작 시각(jump_s), 허용 구간의 양 끝(early_s, late_s), 점프 여유(margin_ms), 입력 기회(opportunities)가 있다. decomposition.csv에는 같은 장애물에서 구한 A, B, C와 그 차이가 있다.
- data/replication의 episodes-*.jsonl은 오프라인 실행기로 다시 실행한 판의 점프 시작 tick과 코스이고, obstacles-*.csv는 장애물별 A, B, C, summary-*.json은 집계다. 40000은 기존 코스(시드 40000~40199), 61000은 새 코스(시드 61000~61199)다.
- A는 속도 7에서 실제로 뛴 점프의 여유, B는 같은 자리에서 속도 8로 뛴다고 가정해 계산한 여유, C는 속도 8에서 실제로 뛴 점프의 여유다.
- Assets/Runner/ResearchBaseline/Runner_v1-refined.onnx의 SHA-256은 ec25949a2bb774e66fed8fba58bfe60d90705b154b075aa9ebaada78c69dd0a4다.

## 논문과 파일에서 이름이 다른 것

코드와 자료의 이름은 실험 당시 그대로 두었다. 논문에서 쓰는 말과는 다음과 같이 대응한다.

| 논문 | 코드와 자료 |
|---|---|
| 고정 AI | policy, agent |
| 규칙 봇 | rule, rule bot |
| 점프 시작 위치, 점프 시작 시각 | takeoff, jump_s |
| 점프 여유 | margin_ms |
| 입력 기회 | opportunities |
| 계산과 실제가 어긋난 장애물 | disagreements |
| 새 코스 | holdout, replication, 61000 |

## 대조값

기존 코스(시드 40000~40199)에서 속도 6, 7, 8의 완주 수는 195, 200, 200이다. 속도 7과 8 사이에서 계산과 실제가 어긋난 장애물은 기존 코스 3,616개 중 1,243개(34.38%), 새 코스(시드 61000~61199) 3,605개 중 1,310개(36.34%)다. 두 묶음 모두 속도 7과 8에서 200개 코스를 전부 완주했다.
