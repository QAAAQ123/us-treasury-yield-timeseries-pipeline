# U.S. Treasury Yield Timeseries Pipeline

미국 재무부의 만기별 국채 수익률을 매일 자동으로 수집·정제하고, 10Y–2Y·10Y–3M 일드 스프레드를 계산해 GitHub Pages에 배포하는 배치 데이터 파이프라인입니다. 2026년 11월부터 운영 중입니다.

## 대시보드

- 대시보드: https://qaaaq123.github.io/us-treasury-yield-timeseries-pipeline/
- 만기별 일드 시계열: https://qaaaq123.github.io/us-treasury-yield-timeseries-pipeline/yield_curve.html
- 10Y–2Y, 10Y–3M 스프레드 시계열: https://qaaaq123.github.io/us-treasury-yield-timeseries-pipeline/yield_spread.html

## 운영 현황

2026-12-14 기준입니다.

| 항목 | 내용 |
|---|---|
| 자동 수집 시작 | 2026-11-18 (GitHub Actions 봇 데이터 커밋 12회) |
| 적재 데이터 | 1990-01-02 ~ 2026-12-08, 13,490일 |
| 실행 주기 | 매일 뉴욕 시간 20:00 수집 → 변경 시 커밋 → 배포 |
| 검증 | PR마다 lint·unit·integration 테스트, 매주 수요일 E2E 테스트(실제 Treasury 서버 호출) |

## 주요 기능

- 미국 국채 금리 데이터 매일 자동 수집
- 만기별 일드 시계열 정제, 정합성 검증, 중복 제거
- 날짜 기준 upsert 증분 적재로 누락 영업일 자동 복구
- 10Y–2Y 및 10Y–3M 일드 스프레드 계산
- 일드·스프레드 시계열 인터랙티브 시각화 및 GitHub Pages 자동 배포

## 대상 지표

| 지표 | 정의 | 의미 | 실제 활용 |
|---|---|---|---|
| 일드 시계열 | 만기별 국채 수익률의 날짜별 변화 | 금리 환경과 만기별 금리 추이 | 금리 추이 분석, 스프레드 계산의 기초 데이터 |
| 10Y–2Y Yield Spread | 10년물 금리 − 2년물 금리 | 장기 금리와 중기 금리 간 차이 | 장단기 금리 역전 모니터링, 채권시장 분석 및 경기 전망 |
| 10Y–3M Yield Spread | 10년물 금리 − 3개월물 금리 | 장기 금리와 단기 금리 간 차이 | 뉴욕 연은의 경기침체 확률 추정 모델, 경기 선행 지표 분석 |

일반적으로 스프레드가 음수인 상태는 수익률 곡선의 역전을 의미합니다.

## 기술 스택

| 기술 | 용도 |
|---|---|
| Python | 데이터 파이프라인 구현 |
| pandas | 데이터 정제 및 변환 |
| requests | API 데이터 수집 |
| Plotly | 인터랙티브 시계열 시각화 |
| JupyterLab | 데이터 탐색, 분석 및 시각화 검증 |
| pytest | 데이터 처리 및 계산 로직 테스트 |
| Ruff | 코드 검사 및 포맷팅 |
| GitHub Actions | 파이프라인 정기 실행 및 자동화 |
| GitHub Pages | 시각화 결과물 배포 |

스택 선택 근거는 [스택 결정 문서](docs/planning/stack_decisions.md)에 정리되어 있습니다.

## 파이프라인 구조

매일 수집·검증한 뒤, CSV가 바뀐 날만 대시보드를 다시 배포합니다.

```mermaid
flowchart LR
    API["미 재무부<br/>국채 금리 API"]

    subgraph collect["GitHub Actions · collect (매일 20:00 뉴욕)"]
        direction LR
        N1["① 수집<br/>2개년 XML 조회로<br/>누락 자동복구"]
        N2["② 정제<br/>XML 변환<br/>휴장일·미발행 정제"]
        N3["③ 검증<br/>날짜 누락·중복·정렬<br/>위반 시 중단"]
        N4["④ 저장<br/>날짜 upsert<br/>CSV 변경 시만 커밋"]
        N1 --> N2 --> N3 --> N4
    end

    INIT["초기 적재 (최초 1회)<br/>1990년~ 운영 시작일"]
    CSV[("CSV 2개 · GitHub Repo<br/>금리 14종 · 스프레드 2종")]

    subgraph deploy["GitHub Actions · deploy (CSV 커밋 시 collect가 호출)"]
        N5["⑤ 시각화<br/>Plotly HTML 차트"]
    end

    N6["⑥ 대시보드<br/>GitHub Pages<br/>금리·스프레드 차트"]

    FC["collect 실패 시<br/>저장·배포 중단 · 알림 메일"]
    FD["deploy 실패 시<br/>배포 중단 · 기존 페이지 유지"]

    N1 -- 요청 --> API
    API -- XML --> N1
    N4 --> CSV
    INIT -.-> CSV
    CSV --> N5 --> N6
    collect -.-> FC
    deploy -.-> FD

    style FC stroke:#e00,stroke-dasharray:5 5
    style FD stroke:#e00,stroke-dasharray:5 5
    style INIT stroke-dasharray:5 5
```

### 1. 데이터 수집

미국 재무부에서 제공하는 XML 데이터를 활용해 만기별 국채 금리를 수집합니다. 최초 1회 전체 데이터를 수집해 CSV로 적재하고, 이후에는 매일 전년도와 올해 데이터를 받아 증분 적재(날짜 기준 upsert)하므로, 장애 등으로 빠진 날짜도 다음 실행에서 복구됩니다.

### 2. 데이터 정제 및 검증

날짜 형식, 결측치, 중복 데이터 및 금리 값의 유효성을 검증하고, 휴장일과 만기별 결측 데이터를 정책에 따라 처리합니다.

### 3. 스프레드 계산

정제된 만기별 일드 시계열을 바탕으로 10Y–2Y 및 10Y–3M 스프레드를 계산하여 CSV(`data/mart/`)로 저장합니다.

### 4. 시각화

Plotly를 활용해 다음 두 가지 인터랙티브 시계열 그래프를 생성합니다.
- 만기별 일드 시계열 그래프
- 10Y–2Y 및 10Y–3M 스프레드 시계열 그래프

### 5. 자동화 및 배포

GitHub Actions를 이용해 데이터 수집과 배포를 자동화하고, GitHub Pages를 통해 결과를 공개합니다.

- Collect: 매일 뉴욕 시간 20시에 증분 데이터를 수집하여 CSV가 변경되면 커밋하고 Deploy를 실행합니다.
- Deploy: CSV를 바탕으로 Plotly HTML을 생성하여 GitHub Pages에 배포합니다.
- CI / E2E: Pull Request에서 lint, unit·integration 테스트를 실행하고, E2E 테스트는 매주 수요일에 실행합니다.

## 트러블슈팅

### Treasury XML URL 변경으로 수집 실패 ([#10](https://github.com/QAAAQ123/us-treasury-yield-timeseries-pipeline/issues/10))

- 문제: 매주 E2E 테스트와 매일 collect 워크플로가 연도·월 단위 요청에서 404로 실패했습니다.
- 원인: Treasury가 쿼리 파라미터 방식(`pages/xml?...`) URL을 연도별 파일(`par-yield-curve-rates-{year}.xml`)과 당월 파일 경로로 바꿨습니다.
- 해결: 바뀐 URL로 수집 코드를 수정했습니다. 응답 XML 구조는 같아 파싱 코드는 그대로 썼습니다. 실제 서버를 호출하는 주간 E2E 테스트가 이 변경을 잡아냈습니다.

### 증분 적재의 누락 데이터 미복구 ([#12](https://github.com/QAAAQ123/us-treasury-yield-timeseries-pipeline/issues/12))

- 문제: 2026-11-28 ~ 11-30 데이터가 CSV에서 빠졌고, 이후 실행에서도 복구되지 않았습니다.
- 원인: 증분 적재가 실행 시점의 당월만 조회해서, 월말 영업일 데이터가 공개 지연·장애로 빠지면 다시 받을 경로가 없었습니다. 월 경계 휴장일 레코드도 생성되지 않았습니다.
- 해결: 매일 전년도와 올해, 2개년 연도별 데이터를 받아 날짜 기준으로 upsert하도록 바꿨습니다. CSV 마지막 값으로 채우는 방식은 누락 영업일에 틀린 값을 조용히 저장할 수 있어 쓰지 않았습니다. 요청은 하루 2건으로 늘었지만 월·연도 경계 공백과 누락 영업일이 별도 로직 없이 다음 실행에서 복구됩니다.

### 2027년 연도 전환 대응 ([#13](https://github.com/QAAAQ123/us-treasury-yield-timeseries-pipeline/issues/13), 모니터링 중)

Treasury가 지난 연도 파일을 아카이브로 옮기면 초기 적재의 아카이브 구간이 바뀔 수 있습니다. 2027년 첫 영업일에 파일 제공 구조를 확인하고 대응합니다.

## 시작하기

### 요구 사항

- Python 3.11 이상
- pip

### 1. 저장소 복제

```bash
git clone https://github.com/QAAAQ123/us-treasury-yield-timeseries-pipeline.git
cd us-treasury-yield-timeseries-pipeline
```

### 2. 가상환경 생성 및 활성화

Linux 환경 기준입니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. 의존성 설치

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

프로젝트 의존성은 `pyproject.toml`에서 관리합니다.

### 4. 테스트 및 코드 검사

```bash
pytest                # unit 테스트 
pytest -m integration # integration 테스트
pytest -m e2e         # E2E 테스트
ruff check .          # 린팅
ruff format --check . # 포맷팅
```

## 문서

- [데이터 용어 사전](docs/data_glossary.md): 휴장일, 관측일, 증분 적재 등
- [모듈별 설계](docs/feature/)
- [데이터 정책·스택 결정](docs/planning/)
- [E2E 테스트 시나리오](docs/test/pipeline_e2e_test.md)
- [회고](docs/retro/review.md)

## 데이터 출처

- [U.S. Department of the Treasury(미 재무부)](https://home.treasury.gov/)

## 라이선스

이 프로젝트의 라이선스는 저장소의 `LICENSE` 파일을 참조하세요.