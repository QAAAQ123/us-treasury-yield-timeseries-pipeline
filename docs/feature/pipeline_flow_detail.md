# 파이프라인 세부 흐름(pipeline.py)

- 최종 수정일: 2026-12-25

Treasury의 업데이트 시간 정책은 [Treasury Yield Curve Methodology](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology)에서 확인할 수 있다.

## 1. 적재 파이프라인

| 단계 | 초기 적재(`run_initial_pipeline`) | 증분 적재(`run_incremental_pipeline`) |
|---|---|---|
| 1. 수집 | 1990-2023 통합 아카이브 + 2024년 ~ 올해 연도별 XML | 전년도, 올해 연도별 XML |
| 2. 파싱 | `parse_yield_curve_records` | 왼쪽과 같음. 레코드가 없으면 종료 |
| 3. 수집 검증 | `validate_records` | 왼쪽과 같음 |
| 4. 결측 처리 | `handle_missing_data` | 왼쪽과 같음 |
| 5. DataFrame 변환 | `create_yield_curve_dataframe` | 왼쪽과 같음 |
| 6. CSV 저장 | `initialize_csv`: 전체를 새로 저장 | `update_csv`: 날짜 기준 upsert |

- 레코드는 연도 순서대로 합친다. `handle_missing_data`가 날짜 오름차순 입력을 요구하기 때문이다.
- 한 연도라도 요청에 실패하면 저장하지 않고 중단한다.
- 초기 적재는 자동으로 실행하지 않는다.

### 증분 추출을 고른 이유

| 방식 | 판단 |
|---|---|
| 전체 추출 | 데이터가 작아 가능하지만, 과거 데이터가 바뀔 가능성이 거의 없어 매번 받을 이유가 없다 |
| 증분 추출 | 영업일마다 한 행만 추가되므로 가장 적합하다 |
| CDC | 원천에서 UPDATE·DELETE가 거의 일어나지 않아 적용할 이유가 부족하다 |

한 번에 받는 범위를 정한 과정은 [README 트러블슈팅](../../README.md#트러블슈팅)에 있다.

## 2. 시각화 파이프라인(generate_visualizations)
1. Curve, Spread CSV를 DataFrame으로 읽는다.
2. `create_curve_chart_html`, `create_spread_chart_html`로 HTML 문자열을 만들어 반환한다.

자동 실행과 배포는 [워크플로 문서](deploy_strategy.md)에 정리한다.
