# tests/

## 계층과 실행

| 디렉터리 | 마커 | 외부 호출 | 실행 시점 |
|---|---|---|---|
| `unit/<모듈명>/` | 없음 | 없음 (`requests_mock`, `unittest.mock`) | `pytest`, PR CI |
| `integration/` | `@pytest.mark.integration` | 실제 Treasury 서버 | `pytest -m integration`, PR CI |
| `e2e/` | `@pytest.mark.e2e` | 실제 서버, 전체 파이프라인 | `pytest -m e2e`, 매주 수요일 |

- `pyproject.toml`의 `addopts = "-m 'not integration and not e2e'"` 때문에 그냥 `pytest`를 실행하면 unit 테스트만 돈다. 명령줄에서 `-m`을 주면 이 설정을 덮어쓴다.
- integration과 e2e 테스트에는 **반드시 마커를 붙인다.** 빠뜨리면 unit 실행에 섞여 네트워크 호출이 일어난다.
- 단일 테스트 실행: `pytest tests/unit/extract/test_validate_args.py::test_valid_year_returns_none`

## unit/

- `src`의 모듈마다 디렉터리가 하나씩 있다: `extract/`, `transform/`, `missing_data/`, `load_csv/`, `visualize/`, `pipeline/`.
- 테스트 파일은 함수 하나당 하나씩 둔다: `test_<함수명>.py`. 비공개 헬퍼(`_validate_args`, `_merge` 등)도 직접 import해서 테스트한다.
- 테스트 이름은 `test_<조건>_<결과>` 형식이다. 예: `test_non_200_status_raises_httperror`
- 패턴
  - HTTP 호출: `requests_mock` fixture로 URL 상수(`YIELD_CURVE_YEAR_URL.format(year=...)`, `YIELD_CURVE_ARCHIVE_URL.format(...)`)를 mock한다. 검증 단계에서 실패하는 케이스는 `requests_mock.call_count == 0`까지 확인한다.
  - load_csv: `patch.object(load_csv, "_validate" / "_save")`, `patch.object(load_csv.pd, "read_csv")`로 I/O를 끊은 뒤 `save.call_args`를 검증한다.
  - transform: XML 바이트 문자열을 테스트 안에 그대로 넣는다.
  - missing_data: `_make_record(date, **overrides)` 같은 로컬 헬퍼로 레코드를 만든다.
  - pipeline: `monkeypatch.setattr(pipeline, "TODAY", ...)`로 날짜를 고정하고, 연도별 URL을 `requests_mock`으로 mock한다. `patch.object(pipeline, "update_csv")`로 CSV 쓰기를 끊고 `call_args`로 적재될 DataFrame을 검증한다.
  - 여러 입력을 시험할 때는 `@pytest.mark.parametrize`를 쓴다.
- fixture
  - `tests/conftest.py`: `valid_df`(CURVE_DTYPE_MAP 스키마를 따르는 2행 DataFrame)
  - `unit/visualize/conftest.py`: `curve_df`, `spread_df`

## integration/

- 실제 서버에 요청을 보내므로, 요청 연도는 Treasury가 실제로 제공하는 범위 안에서 고른다.
  - 연도별 URL은 2024년 이상만 된다.
  - 아카이브는 `SUPPORTED_ARCHIVE_RANGES`의 구간만 된다.
  - 올해 연도별 데이터는 실행 시점에 따라 내용이 달라진다.
- 특정 월만 필요하면 연도별 데이터를 받은 뒤 DataFrame에서 필터링한다(`test_update_csv_with_real_data.py`의 `_filter_october_2025` 참고).
- CSV를 쓰는 테스트는 `tmp_path`와 `monkeypatch.setattr(load_csv, "CURVE_PATH", ...)`로 경로를 바꿔, 실제 `data/mart/`를 건드리지 않는다.

## e2e/

- `pipeline.run_initial_pipeline()`과 `run_incremental_pipeline()`을 실제로 실행한다.
- 실행 전에 CSV 경로를 **`load_csv`와 `pipeline` 두 모듈 모두** monkeypatch해야 한다. pipeline이 경로 상수를 이름으로 import하기 때문이다. 하나라도 빠뜨리면 실제 `data/mart/`가 덮어써진다.
- 증분 테스트의 흐름
  1. 초기 적재를 한다.
  2. 당월의 마지막 레코드를 삭제한다.
  3. 증분 적재를 실행해 그 레코드가 복구되는지 검증한다.
  4. 증분 적재를 한 번 더 실행해 결과가 같은지(멱등성) 검증한다.
  - 당월 데이터가 없으면(월초 등) skip한다.
- 월·연도 경계 복구 테스트(이슈 #12)
  - 초기 적재는 module scope fixture `initial_csv`에서 한 번만 실행하고, 각 케이스는 결과 CSV를 `tmp_path`로 복사해 쓴다.
  - 전년도 12-25 ~ 올해 01-07, 전월 마지막 7일 ~ 당월 첫 7일 구간을 지운 뒤 증분 적재가 초기 적재와 같은 값으로 복구하는지 검증한다.
- 시나리오 상세는 `docs/test/pipeline_e2e_test.md`에 있다.
