# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 개요

미 재무부(Treasury)의 Daily Par Yield Curve XML을 수집·정제해 CSV로 적재한다. 그 데이터로 10Y–2Y·10Y–3M 스프레드를 계산하고, Plotly HTML을 만들어 GitHub Pages에 배포하는 배치 파이프라인이다. 코드 주석, docstring, 문서, 이슈는 한국어로 작성한다.

디렉터리별 상세 안내:
- `src/CLAUDE.md`: 모듈별 책임, 데이터 계약, 외부 URL 구조
- `tests/CLAUDE.md`: 테스트 계층, 마커, 작성 패턴

## 명령어

```bash
source .venv/bin/activate
python -m pip install -e ".[dev]"   # src/ 모듈은 설치해야 import된다

pytest                    # unit만 (pyproject의 addopts가 integration/e2e를 제외함)
pytest -m integration     # 실제 Treasury 서버 호출
pytest -m e2e             # 전체 파이프라인 (실제 서버 호출)
ruff check .
ruff format --check .
```

파이프라인 수동 실행 (GitHub Actions와 같은 방식):
```bash
python -c "from pipeline import run_incremental_pipeline; run_incremental_pipeline()"
python -c "from pipeline import run_initial_pipeline; run_initial_pipeline()"   # data/mart CSV 전체를 다시 만든다
```

## 전체 구조

```
Treasury XML ─▶ src/ (extract → transform → missing_data → load_csv) ─▶ data/mart/*.csv
                                                                          │
                                         src/visualize ◀──────────────────┘
                                               │
                                               ▼
                                   html/ (GitHub Pages)
```

- **초기 적재**(`run_initial_pipeline`): 1990년부터 현재까지 전체 데이터로 CSV를 새로 만든다. 평소에는 실행하지 않는다.
- **증분 적재**(`run_incremental_pipeline`): 전년도와 올해, 2개년 연도별 데이터를 받아 기존 CSV에 날짜 기준으로 upsert한다. 매주 토요일 자동 실행된다(이슈 #15). 월·연도 경계 휴장일과 누락 영업일이 다음 실행에서 복구된다(이슈 #12).
- **시각화**(`generate_visualizations`): CSV를 읽어 HTML 문자열을 만든다. 파일 저장은 `deploy.yaml`이 한다.

## 저장소 레이아웃

- `src/`: 파이프라인 코드. 패키지가 아니라 평면 모듈이다(`from extract import ...`).
- `tests/`: `unit/`, `integration/`, `e2e/`
- `data/mart/yield_curve/yield_curve.csv`, `data/mart/yield_spread/yield_spread.csv`: 실제 운영 데이터다. collect 봇이 매주 커밋하므로 직접 수정하지 않는다. 로컬에서 파이프라인을 실행하면 이 파일이 바뀌니 주의한다.
- `html/index.html`: Pages 대시보드. `yield_curve.html`과 `yield_spread.html`은 deploy 워크플로가 실행 중에 생성하는 파일이라 저장소에는 없다.
- `notebooks/`: XML 파싱, 결측 정책, 시각화 탐색용 노트북. ruff 대상이 아니다.
- `docs/`
  - `feature/`: 모듈별 설계 상세
  - `planning/`: 데이터 정책과 스택 결정
  - `test/`: e2e 시나리오
  - `retro/`: 회고
  - `data_glossary.md`: 데이터 용어 사전(휴장일 = 공휴일 휴장일 + 주말 등). 용어를 새로 쓰거나 뜻이 바뀌면 함께 갱신한다.
  - 코드 동작을 바꾸면 해당 `docs/`도 갱신한다. 기존 설명은 수정·삭제하지 않고 `과거(~시점)` / `현재(시점~, 이슈 #N)` 소제목으로 나누어 현재 내용을 덧붙이고, 문서 상단에 수정일을 추가한다.

## 자동화 (`.github/workflows/`)

- `collect.yaml`
  - 매주 토요일 NY 20:00에 증분 적재를 실행한다.
  - `data/`가 바뀌면 봇이 `data: update Treasury yield data`로 커밋한다.
  - 그다음 `deploy.yaml`을 직접 실행한다. `GITHUB_TOKEN`으로 push한 커밋은 다른 워크플로를 트리거하지 않기 때문이다.
- `deploy.yaml`: 수동 실행 전용이다. HTML을 생성하고 검증한 뒤 Pages에 배포한다.
- `ci.yaml`: PR(main 대상)마다 ruff, unit, integration을 실행한다.
- `e2e.yaml`: 매주 수요일에 e2e를 실행한다. Treasury 측 변경(예: 이슈 #10의 URL 변경)을 잡아내는 역할을 한다.

## 작업 규칙

- 커밋 메시지는 Conventional Commits 형식이고 설명은 한국어로 쓴다. 예: `feat(deploy): ...`, `ci: ...`, `docs: ...`
- 브랜치 이름은 `feat/<설명>`, `fix/<이슈번호>-<설명>` 형식이다.
- main에는 collect 봇의 데이터 커밋이 계속 쌓인다.
- Ruff 설정은 줄 길이 88, 대상 버전 py311이다.
