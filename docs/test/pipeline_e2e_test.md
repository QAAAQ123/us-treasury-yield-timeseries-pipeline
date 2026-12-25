# 파이프라인 E2E 테스트 전략

- 최초 작성일: 2026-11-15
- 최종 수정일: 2026-12-25

## 1. 검증 대상

`run_initial_pipeline`과 `run_incremental_pipeline`을 실제 Treasury 서버로 실행해, 수집부터 CSV 저장까지 확인한다.

`generate_visualizations`는 대상이 아니다. HTML은 `deploy.yaml`과 `tests/unit/visualize/`에서 확인한다.

## 2. 테스트 방식 결정

문제: Treasury가 새 데이터를 발표하지 않은 시점에는 초기 적재와 증분 적재의 결과가 같아, 증분 적재가 동작했는지 알 수 없다.

| 검증 항목 | Fixture XML | External API |
|---|---|---|
| 실제 API 요청 및 XML 수집 | ✕ | ○ |
| 파싱, 결측 처리, DataFrame 생성, CSV 저장 | ○ | ○ |
| 기존 날짜 값 갱신, 새로운 날짜 추가 | ○ | ✕ |
| 결과 재현 | ○ | ✕(발표 시점과 네트워크에 따라 다름) |

결정: External API를 사용한다. 초기 적재 후 CSV에서 일부 날짜를 지우고 증분 적재로 복구되는지 확인한다.

External API로 재현할 수 없는 항목은 DataFrame 기반 단위 테스트로 보완한다.
- `tests/unit/load_csv/test_merge.py`: 값 변경 감지, 신규 날짜 추가
- `tests/unit/load_csv/test_update_csv.py`: 기존 날짜 덮어쓰기, 신규 날짜 병합·정렬, 검증 실패 시 저장 안 함

## 3. 테스트 시나리오

### 공통
- `load_csv`와 `pipeline`의 `CURVE_PATH`, `SPREAD_PATH`를 임시 경로로 바꿔 운영 CSV에 영향을 주지 않는다.
- 모든 시나리오에서 `date`가 중복 없이 오름차순이고, Curve와 Spread의 `date`가 완전히 일치하는지 확인한다.
- 3.2와 3.3은 초기 적재 결과를 **스냅샷**으로 두고 비교한다(`rtol=1e-9`, `atol=1e-9`).

### 3.1 초기 적재
> `tests/e2e/test_run_initial_pipeline_e2e.py`

**검증 항목**
- 두 CSV가 생성되고 데이터 행이 있다.
- 컬럼 구성과 순서가 스키마와 일치하고, `date`는 결측 없는 datetime, 나머지는 숫자 타입이다.
- 스프레드 4종이 Curve로 계산한 값과 일치한다.
- 만기별 제공 기간 밖의 날짜는 해당 만기 값이 결측이다.
- 달력 공백 날짜가 직전 관측값으로 채워져 있다(2024-01-06의 값이 2024-01-05와 같음).

### 3.2 누락 데이터 복구와 멱등성
> `tests/e2e/test_incremental_pipeline.py::test_run_incremental_pipeline_restores_missing_record_and_is_idempotent`

**절차**
1. 초기 적재 후, 현재 연월의 가장 최근 날짜를 두 CSV에서 지운다. 현재 연월의 레코드가 없으면 `skip`한다.
2. 증분 적재를 실행한다.

**검증 항목**
- 지운 날짜가 두 CSV에 스냅샷과 같은 값으로 복구된다.
- 복구된 10Y–2Y, 10Y–3M 스프레드가 Curve로 계산한 값과 일치한다.
- 나머지 레코드, 행 수, 컬럼 구성이 바뀌지 않는다.
- 증분 적재를 한 번 더 실행해도 행 수와 값이 같다.

### 3.3 월·연도 경계 복구(이슈 #12)
> `tests/e2e/test_incremental_pipeline.py::test_run_incremental_pipeline_restores_month_boundary_records`

**삭제 구간**(`pipeline.TODAY` 기준)

| id | 구간 | 포함하는 비영업일 |
|---|---|---|
| `year_boundary` | 전년도 12-25 ~ 올해 01-07 | 성탄절, 신정, 주말 |
| `prev_month_boundary` | 당월 1일 - 7일 ~ 당월 1일 + 6일 | 경계 양쪽의 주말 |

**절차**
1. 초기 적재는 오래 걸리므로 한 번만 실행하고(`initial_csv` fixture), 케이스마다 결과 CSV를 복사해 쓴다.
2. 삭제 구간이 달력상 빠짐없이 채워져 있고 주말을 포함하는지 확인한다. 구간에 데이터가 없으면 `skip`한다.
3. 구간의 레코드를 두 CSV에서 지우고 증분 적재를 실행한다.

**검증 항목**
- 지운 구간의 모든 날짜가 두 CSV에 복구된다.
- 스냅샷에 있던 날짜는 전체가 스냅샷과 일치한다. 그 사이 새 데이터가 공개될 수 있어 스냅샷 날짜로 한정한다.

당월 레코드만 사용하도록 임시로 바꾸면 두 케이스 모두 실패하는 것을 확인했다(2026-12-08).

## 4. 실행 정책
- 기본 `pytest` 실행에서는 제외된다.
- `.github/workflows/e2e.yaml`이 매주 수요일 09:00 KST(00:00 UTC)에 실행한다.
