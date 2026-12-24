# tests/

- `unit/<모듈>/test_<함수명>.py`: 외부 호출 없음. 그냥 `pytest`로 실행
- `integration/`: 실제 Treasury 서버 호출
- `e2e/`: 전체 파이프라인 실행

CRITICAL: integration·e2e 테스트에는 `@pytest.mark.integration` / `@pytest.mark.e2e`를 반드시 붙인다. 빠뜨리면 unit 실행에서 네트워크를 호출한다.

CRITICAL: CSV를 쓰는 테스트는 `CURVE_PATH`·`SPREAD_PATH`를 `load_csv`와 `pipeline` 두 모듈 모두 monkeypatch한다. 하나라도 빠뜨리면 실제 `data/mart/`가 덮어써진다.

- 테스트 이름은 `test_<조건>_<결과>`, 첫 줄에 한 줄 docstring을 쓴다.
