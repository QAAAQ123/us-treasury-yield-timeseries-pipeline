# src/

- `extract.py`: Treasury XML 요청(1990–2023 아카이브, 2024년~ 연도별)
- `transform.py`: XML → 레코드 변환, 레코드 → DataFrame 변환
- `validate_records.py`: 결측 처리 전 수집 검증(날짜 오류는 중단, 영업일 누락은 경고)
- `missing_data.py`: 휴장일 레코드 생성, 만기별 제공 기간 밖 값을 None 처리
- `load_csv.py`: 저장 전 검증, CSV 최초 적재·증분 upsert, 스프레드 계산
- `validate_csv.py`: 저장된 CSV 검증(수집과 분리, 읽기만 함)
- `visualize.py`: Plotly 차트 HTML 생성
- `pipeline.py`: 초기 적재, 증분 적재, 시각화 실행
- `constants.py`: 여러 모듈이 함께 쓰는 상수
- `logger_config.py`: 공용 로거

CRITICAL: `handle_missing_data`에 넣는 레코드는 날짜 오름차순이어야 한다. 증분 적재의 전년도 → 올해 수집 순서를 바꾸지 않는다.

CRITICAL: 만기는 `constants.MATURITIES`에만 정의한다. 두 모듈 이상이 쓰는 상수만 `constants.py`에 둔다.

CRITICAL: Treasury 응답이 200이 아니면(404 포함) `HTTPError`를 내야 한다. URL 변경을 숨기지 않기 위해서다.
