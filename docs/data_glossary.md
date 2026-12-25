# 데이터 용어 사전

최초 작성일: 2026-12-08
1차 수정일: 2026-12-24/수집 주기를 매주 토요일로 변경(이슈 #15)
2차 수정일: 2026-12-24/공용 상수를 `src/constants.py`로 통합
3차 수정일: 2026-12-24/영업일 누락, 수집 검증, 저장 검증 추가(이슈 #16)
4차 수정일: 2026-12-25/저장된 CSV 검증, 오래됨 추가(이슈 #17)

이 프로젝트의 코드, 문서, 이슈에서 특수한 뜻으로 쓰는 데이터 용어만 정리한다. 일반적인 금융·데이터 엔지니어링 용어는 넣지 않는다. 용어의 근거가 되는 상세 문서나 코드는 각 항목에 적어 둔다.

## 1. 날짜

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 관측일 | Treasury가 금리를 발표해 XML에 레코드가 있는 날짜 | `missing_data.py`의 `last_observed_record` |
| 휴장일 | 시장이 열리지 않아 금리가 발표되지 않는 날. **공휴일 휴장일과 주말을 모두 포함한다** | `_has_market_holiday_gap`, `_create_market_holiday_records` |
| 달력 공백 | 두 관측일 사이에 달력상 빠진 날짜 | `docs/planning/initial_data_policy.md` 1.1 |
| 휴장일 레코드 | 달력 공백의 각 날짜에 직전 관측일의 만기별 금리를 복사해 만든 레코드. 그래서 CSV에는 달력상 모든 날짜가 있다 | `handle_missing_data` |
| 기준 시간대 | `America/New_York`. 파이프라인의 오늘 날짜(`pipeline.TODAY`)와 collect 실행 시각이 이 시간대를 따른다 | `docs/feature/pipeline_flow_detail.md` |
| 영업일 누락 | `SIFMA_US` 달력상 영업일인데 원본에 관측일이 없는 날짜. 휴장일인데 원본에 있는 날짜는 해당하지 않는다. 예: 1994-04-27 | `validate_records._find_missing_business_days` |
| 월 경계 / 연도 경계 | 전월(전년도) 마지막 관측일과 당월(올해) 첫 관측일 사이 구간. 휴장일이 끼어 있을 수 있다. 예: 2026-12-31 → 2027-01-04 사이의 01-01 ~ 01-03 | 이슈 #12 |

- 휴장일 판정 한계: 영업일 달력 데이터를 쓰지 않으므로, 영업일 데이터가 빠져도 달력 공백으로 보고 휴장일 레코드로 채운다(`docs/planning/initial_data_policy.md` 1.1).
  - 현재(2026-12-24~, 이슈 #16): 초기·증분 적재 모두 결측 처리 전에 수집 검증으로 영업일 누락을 경고한다. 채우는 방식은 같다.

## 2. 금리와 지표

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 만기별 제공 기간 정책 | 만기마다 최초 제공일이나 중단 기간이 있어, 그 기간 밖의 값은 `None`으로 바꾼다. 예: 20Y는 1993-10-01부터, 30Y는 2002-02-18 ~ 2006-02-08 중단 | `MATURITY_AVAILABLE_FROM`, `MATURITY_UNAVAILABLE_PERIODS` |
| Yield Curve (Curve) | 이 프로젝트에서는 날짜별 만기별 금리 데이터셋(`yield_curve.csv`)을 뜻한다 | `CURVE_PATH` |
| Yield Spread (Spread) | 이 프로젝트에서는 10Y–2Y(`spread_10y_2y`), 10Y–3M(`spread_10y_3m`) 두 가지만 뜻한다. `yield_spread.csv`에 저장한다 | `_to_spread`, `SPREAD_PATH` |

## 3. 데이터 구조

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 레코드 | 하루치 데이터를 담은 `dict`. `date`(`date`)와 만기별 금리(`float` 또는 `None`)로 이루어진다 | `src/CLAUDE.md` 데이터 계약 |
| 필드명 매핑 | XML 원본 필드를 프로젝트 필드로 바꾸는 규칙. `NEW_DATE` → `date`, `BC_10YEAR` → `yield_10y` 등 | `RECORD_KEY_MAP` (과거(~2026-12-24): transform.py, missing_data.py 중복 정의 / 현재(2026-12-24~): constants.py의 `MATURITIES`에서 생성) |
| 정상 결측 | 오류가 아닌 결측. 휴장일의 달력 공백과 만기별 제공 기간 밖의 값이 해당한다 | `docs/planning/initial_data_policy.md` 1장 |

## 4. 수집과 적재

| 용어 | 정의 | 코드·문서 |
|---|---|---|
| 아카이브 XML | 1990–2023년 데이터를 묶은 Treasury 정적 XML. 지원 구간만 요청할 수 있다 | `fetch_yield_curve_archive_xml`, `SUPPORTED_ARCHIVE_RANGES` |
| 연도별 XML | `par-yield-curve-rates-{year}.xml`. 2024년부터 올해까지 제공하며, 올해 파일에는 당월 데이터까지 들어 있다 | `fetch_yield_curve_xml` |
| 당월 XML | `current-month.xml`. 이슈 #12 이후 사용하지 않으며 요청 함수도 제거했다 | `docs/feature/extract_data.md` 8장 |
| 초기 적재 | 아카이브 XML과 연도별 XML로 전체 기간 CSV를 새로 만드는 작업. 평소에는 실행하지 않는다 | `run_initial_pipeline` |
| 수집 검증 | 수집 원본 레코드를 결측 처리 전에 검사하는 단계. date 누락과 날짜 중복·순서 위반은 중단하고, 영업일 누락은 경고만 남긴다 | `validate_records` |
| 저장 검증 | CSV에 쓰기 직전 DataFrame(병합 결과 포함)의 컬럼 구성, date 결측, 날짜 중복·정렬을 검사하는 단계 | `load_csv._validate` |
| 저장된 CSV 검증 | 저장된 Curve·Spread CSV 전체를 수집과 분리된 일정으로 검사하는 단계. 저장 직전의 메모리 데이터를 보는 저장 검증과 다르다 | `validate_csv` |
| 오래됨 | 검증일(뉴욕)과 CSV 마지막 날짜의 차이가 7일 이상인 상태. 수집이 멈췄다는 뜻이다 | `validate_csv.STALE_DAYS` |
| 증분 적재 | 전년도와 올해의 연도별 XML을 받아 기존 CSV에 upsert하는 작업. collect 워크플로가 매주 토요일 실행한다(이슈 #15 이전에는 매일) | `run_incremental_pipeline` |

