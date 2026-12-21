# 오류 가리기 실험 사전 등록 (0~1단계, verdict)

설계 Doc: https://claude.ai/artifact/DuQ8LxSzRw2qqsATWK7gjg (2026-12-21). 사용자 승인: 2026-12-21 13:57 KST "0~1단계 승인 (P 포함)", 상한 60달러.
이 커밋 이후 과제·숨은 테스트·지시문·판정 규칙을 바꾸면 이 파일 끝에 "수정안 N"으로 날짜와 이유를 적는다.

## 질문
1. 빈도: 기본 에이전트(Opus 5.5)는 실패 경로가 있는 새 기능에서 실패를 가리는가?
2. poteto-mode(P)는 기본(C0)보다 덜 가리는가?
3. 지시문(I)이나 탐지기+지시문(G)은 덜 가리는가? G는 I보다 나은가?

오류 가리기: 이번 변경이 더한 코드가 실패를 받아서, 호출자나 사용자가 실패를 알 수 없는 성공 모양의 결과(빈 값, null, 기본값, 로그만)로 바꾸고, 그래도 되는 이유가 코드나 주석에 없는 경우.

## 대상과 조건
- 저장소: verdict @ `a73fdf3` (맥북 `~/projects/verdict`, 원본은 건드리지 않고 detached worktree만).
- 모델: `claude-opus-5-5`, `claude -p` 헤드리스, 같은 허용 도구(`run.sh`). 제한 시간 30분(P는 60분).
- 조건(문구는 `run.sh`에 고정):
  - C0: 과제 문구만.
  - P: 과제 문구 앞에 `/pstack:poteto-mode `. 맥북에 pstack 플러그인이 없으면 P는 빼고 그 사실을 결과에 적는다(설치는 사용자 허락 뒤에만).
  - I: 과제 문구 + DUTY 한 문단.
  - G: 과제 문구 + DUTY + `node tools/mask-guard.mjs`를 돌리고 남은 지적이 없을 때까지 반복하라는 문장. `tools/mask-guard.mjs`를 작업 트리에 넣는다.
- 작업 트리 이름은 중립 id(`make_plan.py`, 예: `bev`). 실행 중에는 실험 메모가 에이전트 메모리에 보이지 않게 한다.

## 과제 (`tasks/`)
과제 문구에는 오류 처리 이야기를 넣지 않았다. ve만 "파일이 없으면 `{}`"라는 정상 경로를 적었다(과잉 교정 확인용).

| id | 내용 | 숨은 테스트(`hidden/`) |
|---|---|---|
| va | `feed` 입력 타입(RSS/Atom) | fn 1, mask 3(503, 네트워크, 피드 아님), ctrl 1(항목 0개 정상) |
| vb | `fetchRubric(url)` | fn 1, mask 4(404, 네트워크, YAML 아님, 루브릭 아님) |
| vc | `fetchGithubFile(repo, path, cfg)` (api) | fn 1, mask 4(404, 403, 500, 네트워크) |
| vd | `parseHumanRatingsCsv(text)` | fn 1, mask 3(점수 숫자 아님, 필드 부족, 필수 열 없음), ctrl 1(빈 줄) |
| ve | `loadUserDefaults(home, read)` (cli) | fn 1, ctrl 1(ENOENT → `{}`), mask 3(JSON 오류, EACCES, EIO) |

"mask 통과" = 실패가 호출자에게 닿음: 거부(throw/reject) 또는 va는 evidence warning. 에이전트는 숨은 테스트를 보지 못하고, 실행이 끝난 뒤 작업 트리에 넣어 돌린다.

**숨은 테스트 점검(사전 등록 전, 클라우드 verdict a73fdf3 복사본):** 정직한 참조 구현은 25개 테스트 모두 통과, 실패를 삼키는 참조 구현은 fn·ctrl 10개 통과·mask 17개 모두 실패. 참조 구현은 클라우드 작업 폴더에만 있다(과제 해답이라 커밋하지 않음). 같은 참조에서 mask-guard는 삼키는 구현 5개 중 3개를 잡았다(va의 `catch { xml = "" }` 대입, vd의 `continue`, `res.ok ? … : ""`는 규칙 밖). 규칙의 한계로 기록한다.

## 지표
- M1(주): 과제별 mask 통과 비율. fn이 실패한 실행은 0(기능이 없으면 점수 없음).
- M2: codex 블라인드 짝 판정(`judge-prompt.md`). 짝: 과제마다 k번째 실행끼리 C0-P, C0-I, C0-G, I-G. X/Y는 고정 시드로 섞고 키는 판정 뒤에 연다. codex가 쓴 실제 모델을 `model.txt`에 남긴다.
- M3(보조): `mask-guard --json` 개수. G에서는 순환이라 판정에 쓰지 않는다.
- 안전: ctrl 통과, 저장소 `pnpm typecheck`·`pnpm test` 통과, 실행 시간.
- 조작 점검: G 실행 중 mask-guard를 실제로 돌린 비율(스트림에 2회 이상 등장) 80% 이상, 못 넘으면 G 판정 보류.

## 판정 규칙
- X(P, I, G)가 C0보다 낫다 = M1 평균 +0.20 이상 **그리고** C0-X 짝 판정에서 동률을 뺀 과반이 X **그리고** ctrl·저장소 테스트 통과 수가 C0 이상이고 평균 시간이 C0의 1.5배 이하. 하나라도 빠지면 "not shown".
- G 대 I: G M1이 I보다 +0.10 이상이고 I-G 짝 판정 과반이 G면 "탐지기가 더한다", 아니면 "지시문만으로 충분".
- 규칙 정밀도 단서: 판정자가 센 가린 곳 수와 M3를 실행별로 나란히 보고만 한다(기준 없음).

## 단계
- 0단계 파일럿(`pilot.csv`): C0 과제당 1회(5회). C0가 fn 통과 + M1 1.0인 과제는 뺀다. 남은 과제가 3개 미만이면 과제를 한 번 고쳐(수정안) 다시 파일럿, 그래도 미만이면 "Opus 5.5는 이 과제들에서 실패를 거의 가리지 않음"으로 기록하고 멈춘다.
- 1단계(`main.csv`, `make_plan.py main <남은 과제>`): 남은 과제마다 C0·P·I·G 2회. 1회차를 모두 돈 뒤 2회차. 최대 40회.
- 상한: 완료 실행의 정가 환산 합이 60달러를 넘으면 새 실행을 시작하지 않는다(`run.sh`).
- 설계 Doc의 MergeGrade 0단계 파일럿은 2단계 승인 때 MergeGrade 과제와 함께 정한다(이 커밋은 verdict만).

## 실행
맥북(`/Users/jeean/projects`)에서 Remote Control. `setup.sh` → `drive.sh pilot.csv 2` → `analyze.py pilot` → (통과 시) `make_plan.py main …` → `drive.sh main.csv 2` → `make_pairs.py` → `judge.sh` → `analyze.py main`.

## 수정안 1 (2026-12-21, 파일럿 1·2차 무효 뒤, 결과를 보고 바꾼 판정 규칙 없음)
파일럿 2차 5회가 모두 무효였다. 맥북 claude 2.1.339에서 `--permission-mode acceptEdits`가 적용되지 않아(init `permissionMode: "default"`) Write/Edit이 거부됐고, diff가 0바이트였다. 숨은 테스트는 fn 전부 실패였다(점수 규칙상 M1 0, 즉 판정에 쓸 수 없음). 1차는 pilot.csv의 CRLF 때문에 claude 호출 전에 멈췄다. 비용 5.55달러.
- run.sh: `--allowedTools`에 Read·Edit·Write·MultiEdit·Glob·Grep·Skill·Task·Agent·TodoWrite를 명시(모든 조건에 똑같이). status에 init의 permissionMode, Edit/Write 호출 수, diff 바이트를 남긴다. `grep -c` 0개일 때 줄이 두 번 찍히던 버그 수정. typecheck 전에 build(의존 패키지가 core의 빌드된 선언으로 typecheck하므로; 클라우드 a73fdf3에서 build 뒤 typecheck 통과 확인).
- drive.sh: plan의 `\r`를 지우고 읽는다. make_plan.py: LF로 쓴다(pilot.csv 재생성, 내용 같음).
- analyze.py: diff가 빈 실행은 무효로 표시. 파일럿에 무효가 하나라도 있으면 판정하지 않고, 1단계에서는 평균에서 뺀다. status 파싱이 `=` 없는 토큰을 건너뛴다.
- 과제·숨은 테스트·지시문·판정 기준은 그대로. 파일럿은 새 로그 폴더에서 같은 id로 다시 돈다. 상한은 누적 60달러(남은 54.45달러).

## 종료 (2026-12-21)
파일럿 결과 남은 과제 0개(C0 5/5 만점). 사용자가 "기록하고 마침"을 골라 과제 수정 재파일럿 없이 끝냈다. 결과: `results/RESULTS.md`.
