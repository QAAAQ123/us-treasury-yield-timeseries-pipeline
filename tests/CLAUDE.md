# tests/

- `unit/<모듈>/`은 외부 호출 없음, `integration/`은 실제 Treasury 데이터로 모듈 확인, `e2e/`는 적재 파이프라인 전체 실행
- 테스트 이름은 `test_<조건>_<결과>`, 첫 줄에 한 줄 docstring을 쓴다.

CRITICAL: integration·e2e 테스트에는 `@pytest.mark.integration` / `@pytest.mark.e2e`를 붙인다. 빠뜨리면 기본 `pytest`가 네트워크를 호출한다.

CRITICAL: CSV를 쓰는 테스트는 `load_csv`의 `CURVE_PATH`·`SPREAD_PATH`를 임시 경로로 monkeypatch한다. 빠뜨리면 `data/mart/`가 덮어써진다. 모듈마다 이름으로 import하므로 `constants`를 바꾸는 것은 효과가 없고, CSV를 읽는 `pipeline`·`validate_csv`도 각각 바꿔야 한다.
