# src/

파이프라인 모듈이 있는 디렉터리다. 패키지(`__init__.py`)가 아니다. 서로 `from extract import ...`처럼 평면으로 import한다. `pyproject.toml`에 모듈 목록을 두지 않고, setuptools가 `src/*.py`를 모두 모듈로 자동 등록한다(src 레이아웃 자동 탐색). 그래서 `src/`에 둔 `.py`는 연습용이라도 설치 대상이 되고, `__init__.py`가 있는 폴더를 만들면 패키지로 함께 잡힌다.

## 데이터 흐름과 타입 계약

```
extract        → bytes | None                          (XML 원문, entry 존재 여부는 검사하지 않음)
transform      → list[dict[str, date | float | None]]  (parse_yield_curve_records)
missing_data   → 같은 형태의 레코드 목록               (휴장일 레코드 추가, 정책 위반 값은 None)
transform      → pd.DataFrame                          (create_yield_curve_dataframe, wide format)
load_csv       → data/mart/*.csv                       (Curve와 Spread를 항상 함께 저장)
visualize      → str                                   (Plotly HTML)
```

`pipeline.py`가 이 단계들을 조립한다. 각 모듈은 자기 책임만 진다. 예를 들어 extract는 응답이 비었는지 따지지 않고, 값의 품질 처리는 missing_data가 맡는다.

## 모듈별 참고

### constants.py
- 두 모듈 이상에서 쓰는 상수를 모은다. 한 모듈에서만 쓰는 상수(URL, `MATURITY_AVAILABLE_FROM`, `VISIBLE_CURVE` 등)는 그 모듈에 둔다.
- 만기는 `MATURITIES`(XML 필드, 열 이름, 차트 라벨)에만 정의한다. `RECORD_KEY_MAP`, `YIELD_DTYPES`, `CURVE_DTYPE_MAP`, `CURVE_LABELS`는 여기서 만든다. 만기를 추가·변경할 때는 `MATURITIES`만 고친다.
- 그 외: `SPREAD_LABELS`, `SPREAD_DTYPES`, `NY_TZ`, `CURVE_PATH`, `SPREAD_PATH`

### extract.py
파이프라인이 쓰는 Treasury URL은 두 종류다.
- `fetch_yield_curve_archive_xml(start, end)`: 1990–2023 정적 아카이브. `SUPPORTED_ARCHIVE_RANGES`에 있는 구간만 허용한다.
- `fetch_yield_curve_xml(year)`: 2024년부터 현재 연도까지, `par-yield-curve-rates-{year}.xml`. 2023년 이하는 Treasury가 404를 반환하므로 `_validate_args`가 막는다.
- 응답이 200이 아니면 `requests.HTTPError`를 던진다. 404도 예외다. URL 변경 같은 Treasury 측 변경을 조용히 넘기지 않기 위해서다(이슈 #12에서 결정). 본문이 비어 있으면 `None`을 반환한다.
- `current-month.xml`(당월) 요청 함수는 이슈 #12에서 제거했다. 증분 적재도 연도별 URL을 쓴다.
- 2026-12에 구 `pages/xml?data=...&field_tdr_date_value=...` 엔드포인트가 폐기됐다(이슈 #10). 다시 쓰지 않는다.

### transform.py
- XML의 `m:properties` 요소를 dict로 파싱한다.
- `RECORD_KEY_MAP`(`NEW_DATE`→`date`, `BC_10YEAR`→`yield_10y` 등)으로 필드 이름을 바꾸고, 날짜는 `date`, 금리는 `float`로 변환한다. 빈 값은 `None`이 된다.
- `create_yield_curve_dataframe`은 입력 리스트를 **제자리에서 정렬**한다.

### missing_data.py
- `handle_missing_data(records)`의 입력은 **날짜 오름차순이어야** 한다. 순서가 맞지 않거나 날짜가 중복되면 `ValueError`가 난다. 입력 dict를 직접 수정한다.
- 관측일 사이에 공백(주말, 휴장일)이 있으면 그 날짜마다 직전 관측값을 복사한 레코드를 만든다. 그래서 CSV는 달력상 모든 날짜를 갖는다.
- 공백 채우기는 입력으로 받은 레코드 범위 안에서만 동작한다. 그래서 증분 적재는 전년도와 올해, 2개년 레코드를 함께 넣어 월·연도 경계의 휴장일이 채워지게 한다(이슈 #12).
- 만기별로 데이터가 제공된 기간이 다르다(`MATURITY_AVAILABLE_FROM`, `MATURITY_UNAVAILABLE_PERIODS`, 예: 20Y는 1993-10부터, 30Y는 2002–2006 중단). 이 기간 밖에 있는 값은 None으로 바꾼다.

### load_csv.py
- 스키마 기준은 `CURVE_DTYPE_MAP`이고, 날짜를 뺀 금리 열은 `YIELD_DTYPES`다. 경로 상수는 `CURVE_PATH`와 `SPREAD_PATH`다. 모두 `constants.py`에서 import한다.
- `initialize_csv`: 정렬 → `_validate` → `_save` 순서로 동작한다.
- `update_csv`: 신규 데이터를 검증한 뒤 기존 CSV와 `_merge`한다. 날짜가 겹치면 신규 값이 우선한다. 이어서 정렬하고 다시 검증한 뒤 `_save`한다.
- `_save`는 Curve를 저장할 때마다 `_to_spread`로 Spread를 다시 계산해 함께 덮어쓴다. 따라서 두 CSV의 날짜 열은 항상 같다.

### pipeline.py
- `TODAY`는 America/New_York 시간대 기준이며, 모듈을 import할 때 한 번 계산된다.
- `run_incremental_pipeline`은 `TODAY.year - 1`, `TODAY.year` 순서로 연도별 XML을 받아 레코드를 합친다. `handle_missing_data`가 날짜 오름차순 입력을 요구하므로 순서를 바꾸지 않는다.
- `CURVE_PATH`와 `SPREAD_PATH`를 constants에서 이름으로 import해 쓴다(load_csv도 같다). 그래서 테스트에서 경로를 바꿀 때는 두 모듈 모두 monkeypatch해야 한다.

### visualize.py / logger_config.py
- visualize는 DataFrame을 받아 HTML 문자열만 반환한다. Curve 차트는 처음에 3M, 2Y, 10Y만 표시한다(`VISIBLE_CURVE`).
- 로깅은 `from logger_config import logger`(루트 로거, INFO 레벨)로 한다.

## 코드 스타일

- Google 스타일 docstring(`Args`, `Returns`, `Raises`)을 한국어로 쓴다.
- 비공개 헬퍼는 `_` 접두사를 붙이고, 공개 함수 아래에 둔다. unit 테스트는 비공개 헬퍼도 직접 import해서 검증한다.
- 타입 힌트는 `int | None`처럼 PEP 604 형식으로 쓴다.
