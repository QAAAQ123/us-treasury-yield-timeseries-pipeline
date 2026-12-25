# 데이터 용어 사전

- 최초 작성일: 2026-12-08
- 최종 수정일: 2026-12-25

이 프로젝트의 코드, 문서, 이슈에서 특수한 뜻으로 쓰는 데이터 용어만 정리한다. 일반적인 금융·데이터 엔지니어링 용어는 넣지 않는다. 상세 내용은 각 항목의 코드나 문서에 있다.

## 1. 날짜

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 관측일 | Treasury가 금리를 발표해 XML에 레코드가 있는 날짜 | `missing_data.py`의 `last_observed_record` |
| 휴장일 | 시장이 열리지 않아 금리가 발표되지 않는 날. **공휴일 휴장일과 주말을 모두 포함한다** | `_has_market_holiday_gap` |
| 달력 공백 | 두 관측일 사이에 달력상 빠진 날짜 | [처리 정책](planning/initial_data_policy.md) 1.1 |
| 휴장일 레코드 | 달력 공백을 채우려고 만든 레코드. 그래서 CSV에는 달력상 모든 날짜가 있다 | `_create_market_holiday_records` |
| 기준 시간대 | `America/New_York`. 파이프라인에서 "오늘"은 이 시간대의 날짜다 | `constants.NY_TZ` |
| 월 경계 / 연도 경계 | 전월(전년도) 마지막 관측일과 당월(올해) 첫 관측일 사이 구간. 휴장일이 끼어 있을 수 있다. 예: 2026-12-31 → 2027-01-04 사이의 01-01 ~ 01-03 | 이슈 #12 |

## 2. 금리와 지표

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| Yield Curve (Curve) | 날짜별 만기별 금리 데이터셋(`yield_curve.csv`) | `CURVE_PATH` |
| Yield Spread (Spread) | 이 프로젝트가 계산하는 만기 간 금리 차이 4종과 그 데이터셋(`yield_spread.csv`) | [적재 문서](feature/data_csv_loading_strategy.md) 2장 |

## 3. 데이터 구조

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 레코드 | 하루치 데이터를 담은 `dict`. 날짜와 만기별 금리로 이루어진다 | `parse_yield_curve_records` |
| 정상 결측 | 오류가 아닌 결측 | [처리 정책](planning/initial_data_policy.md) 1장 |

## 4. 수집과 적재

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 초기 적재 | 전체 기간의 CSV를 새로 만드는 작업 | `run_initial_pipeline` |
| 증분 적재 | 최근 데이터만 받아 기존 CSV에 반영하는 작업 | `run_incremental_pipeline` |
