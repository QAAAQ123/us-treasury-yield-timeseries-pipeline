# CSV로 데이터 적재 전략
- 최초 작성일: 2026-10-31
- 1차 수정일: 2026-11-01(DataFrame date의 DType 변경)
- 2차 수정일: 2026-11-17/코드 기준 동기화
- 3차 수정일: 2026-12-24/수집 검증(`validate_records`)과의 역할 구분 추가(이슈 #16)
- 4차 수정일: 2026-12-25/저장된 CSV 검증(`validate_csv`) 추가(이슈 #17)
- 5차 수정일: 2026-12-25/30Y–5Y, 2Y–3M 스프레드 추가(이슈 #22)

## 1. Dataframe 스키마 
```text
Data columns (total 15 columns):
 #   Column      Non-Null Count  Dtype         
---  ------      --------------  -----         
 0   date        30 non-null     datetime64[ns]
 1   yield_1m    30 non-null     float64       
 2   yield_1_5m  30 non-null     float64       
 3   yield_2m    30 non-null     float64       
 4   yield_3m    30 non-null     float64       
 5   yield_4m    30 non-null     float64       
 6   yield_6m    30 non-null     float64       
 7   yield_1y    30 non-null     float64       
 8   yield_2y    30 non-null     float64       
 9   yield_3y    30 non-null     float64       
 10  yield_5y    30 non-null     float64       
 11  yield_7y    30 non-null     float64       
 12  yield_10y   30 non-null     float64       
 13  yield_20y   30 non-null     float64       
 14  yield_30y   30 non-null     float64       
dtypes: datetime64[ns](1), float64(14)
```

## 2. 데이터 예시
```text
date          2026-09-01 00:00:00
yield_1m                     3.85
yield_1_5m                   3.88
yield_2m                     3.89
yield_3m                     3.92
yield_4m                     3.97
yield_6m                      4.0
yield_1y                     4.18
yield_2y                     4.39
yield_3y                     4.46
yield_5y                     4.55
yield_7y                     4.66
yield_10y                    4.79
yield_20y                    5.27
yield_30y                    5.27
Name: 0, dtype: object
```
## 3. 정책
### 1. 저장 위치
  - ./data/mart/yield_curve/yield_curve.csv
  - ./data/mart/yield_spread/yield_spread.csv
### 2. 파일 관리 
- 일드 커브, 일드 스프레드 각 1개씩 총 2개의 파일로 관리한다.
  - 1990년부터 2026년까지 총 37년
  - 365 X 37 = 13505
  - 대략 1만 3천개로 데이터 양이 매우 적기 때문에 하나의 파일로 관리하기에 적합하다
  - 연도별 파일 분리 시기
    - 데이터 규모가 커짐
    - 특정 기간을 자주 조회
### 3. 파일 정보
- 기본 키: date
- 정렬: date 기준으로 오름차순
- 적재 방법: 월별 조회를 통해 데이터를 가져와 중복 제거후 적재
### 4. CSV 저장 형식
- UTF-8
- `,`(쉼표)로 구분
- 날짜 형식: YYYY-mm-dd
- 결측값: 빈 문자열로 저장

## 4. 적재 흐름
공통 사항: 아카이브 및 연도별 records는 DataFrame 변환 전 record 단계에서 결합된 뒤 결측 처리(`handle_missing_data`)를 거쳐 하나의 DataFrame으로 전달된다(`pipeline_flow_detail.md` 참고).
### 1. 최초 적재(initialize_csv)
1. 전체 기간 일드 커브 DataFrame 입력
2. 날짜 기준 오름차순 정렬
3. 날짜 유효성 검증(컬럼 구성, 결측, 중복, 정렬): `_validate`
4. 일드 커브 CSV 저장: `_save`
5. 일드 커브로 일드 스프레드를 계산하여 스프레드 CSV 저장: `_to_spread`
### 2. 증분 적재(update_csv)
1. 신규 연월 일드 커브 DataFrame 입력
2. 신규 일드 커브 DataFrame 유효성 검증(컬럼 구성, 결측, 중복, 정렬)
3. 기존 일드 커브 CSV를 DataFrame으로 변환
4. 기존 데이터와 신규 데이터를 병합: `_merge`
   - 날짜 기준 중복 제거 후 신규 수집 데이터 기준으로 갱신
   - 날짜 기준 오름차순 정렬
   - 추가된 날짜와 값이 바뀐 기존 날짜를 함께 반환
5. 추가된 날짜와 값이 바뀐 날짜가 모두 없으면 CSV 저장을 생략하고 종료(INFO 로그)
   - 추가된 날짜는 INFO, 값이 바뀐 기존 날짜는 WARNING 로그를 남김
6. 병합 결과 유효성 검증
7. 일드 커브 CSV 갱신
8. 갱신된 일드 커브로 일드 스프레드를 계산하여 스프레드 CSV 갱신

## 5. 데이터 검증 항목
### 과거(~2026-12-23)
- date 결측 
- 컬럼 구성
- 날짜 중복
- 날짜 오름차순

### 수집 검증과 저장 검증(2026-12-24~, 이슈 #16)
검증 항목(`_validate`)은 위와 같다. 수집 단계에 `validate_records`가 추가되어 두 검증의 역할을 다음과 같이 나눈다.

| | 수집 검증 `validate_records.validate_records` | 저장 검증 `load_csv._validate` |
|---|---|---|
| 시점 | `handle_missing_data` 이전 | CSV 저장(`_save`) 이전 |
| 입력 | 수집 원본 레코드(`list[dict]`) | 결측을 채운 DataFrame, 병합 결과 DataFrame |
| 검사 | date 누락, 날짜 중복·순서, SIFMA 영업일 누락 | 컬럼 구성, date 결측, 날짜 중복·정렬 |
| 지키는 것 | 원본 데이터가 정상인지 | CSV 스키마와 무결성 |
| 실패 시 | 영업일 누락은 경고, 나머지는 `ValueError` | `ValueError` |

- `_validate`는 제거하거나 통합하지 않는다.
  - 병합 결과(`_merge`)는 `_validate`만 검사한다.
  - 결측 처리·DataFrame 변환 이후의 문제는 저장 직전에만 잡을 수 있다.
  - 초기 적재·증분 적재 모두 수집 검증을 거친 뒤에도 저장 직전에 `_validate`를 다시 거친다.
- 날짜 중복·순서 검사는 두 곳에 있지만 입력과 시점이 달라 각각 유지한다.
- 저장된 CSV 전체 검증
  - 과거(~2026-12-24): 범위 밖이다(이슈 #17).
  - 현재(2026-12-25~, 이슈 #17): 아래의 저장된 CSV 검증이 맡는다.

### 저장된 CSV 검증(2026-12-25~, 이슈 #17)
수집 검증과 저장 검증은 메모리의 데이터만 검사하므로, 저장된 파일의 문제와 수집이 멈춘 상황은 `validate_csv.validate_csv`가 따로 검사한다.

- 시점: 매주 일요일 22:00(America/New_York), `.github/workflows/validate_csv.yaml`
- 입력: 저장된 `yield_curve.csv`, `yield_spread.csv` 전체. 읽기만 하고 수정하지 않는다.
- 실패 시: 두 파일에서 발견한 문제를 모두 모아 `ValueError` → GitHub Issue로 알림
  - 파일을 읽지 못하면 그 파일의 나머지 검사는 하지 않는다.
  - 날짜가 비었거나 중복·순서 오류가 있으면 날짜 공백과 갱신 여부는 검사하지 않는다. 첫 날짜와 마지막 날짜를 믿을 수 없기 때문이다.

| 함수 | 검사 |
|---|---|
| `_read_csv` | 파일 없음, date 컬럼 없음, 날짜·금리 형식 오류, 데이터 행 없음 |
| `_check_columns` | 필수 컬럼 누락 |
| `_check_dates` | 날짜 결측, 중복, 오름차순 |
| `_check_date_gaps` | 첫 날짜와 마지막 날짜 사이에 빠진 달력 날짜 |
| `_check_freshness` | 검증일(뉴욕)과 마지막 날짜의 차이가 7일 이상 |

- 7일로 정한 이유: 주중에 하루라도 영업하면 일요일 기준 차이가 최대 6일이라 통과하고, 토요일 수집이 한 번이라도 실패하면 9일 이상이 되어 잡을 수 있다.
- 빈 금리는 검사하지 않는다. 원천에 값이 없는 것을 그대로 저장한 것이다(만기 미제공 기간, 모든 금리가 빈 2010-10-11 등).
- 영업일 누락은 검사하지 않는다. CSV만으로는 채운 행과 관측한 행을 구분할 수 없어 수집 검증에서 다룬다.
- `load_csv`, `validate_records`와 코드를 공유하지 않는다. 수집과 검증을 분리하기 위해서다.

## 6. 일드 스프레드 생성
- 대상:
  - spread_10y_2y: 10년물 - 2년물
  - spread_10y_3m: 10년물 - 3개월물
  - spread_30y_5y: 30년물 - 5년물
  - spread_2y_3m: 2년물 - 3개월물
- 단위: %p
- 피연산자중 하나라도 없으면 결측 처리
  - 빈 값이 정상인 날짜
    - spread_30y_5y: 2002-02-19 ~ 2006-02-08(30년물 미제공), 2010-10-11
    - spread_2y_3m: 2008-12-10, 2008-12-18, 2008-12-24, 2008-12-25, 2010-10-11
- 차트 라벨은 `constants.SPREAD_LABELS`에 정의한다. 4종 모두 기본으로 표시한다.
- 스프레드 컬럼을 추가하면 CSV를 손으로 고치지 않고 초기 적재(`run_initial_pipeline`)를 다시 실행해 전체 기간을 채운다.


