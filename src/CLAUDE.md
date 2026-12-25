# src/

검증은 세 곳에 나뉘어 있고 합치지 않는다.
- `validate_records.py`: 결측을 채우기 전의 수집 레코드
- `load_csv._validate`: 저장 직전의 DataFrame
- `validate_csv.py`: 저장된 CSV. 수집 코드와 검사 코드를 공유하지 않는다.

CRITICAL: `handle_missing_data`에 넣는 레코드는 날짜 오름차순이어야 한다. 연도별 레코드를 합치는 순서를 바꾸지 않는다.

CRITICAL: Treasury 응답이 200이 아니면(404 포함) `HTTPError`를 내야 한다. URL 변경을 숨기지 않기 위해서다.

- 만기는 `constants.MATURITIES`에만 정의한다. 한 모듈에서만 쓰는 상수는 그 모듈에 둔다.
- 원천에 없는 금리는 빈 값으로 둔다.
