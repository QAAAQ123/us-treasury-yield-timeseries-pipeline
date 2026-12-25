# GitHub Actions 수집·배포·검증 전략

- 최초 작성일: 2026-11-16
- 최종 수정일: 2026-12-25

E2E 워크플로는 [E2E 테스트 문서](../test/pipeline_e2e_test.md)에 정리한다.

## 1. 공통
- `ubuntu-latest`, Python 3.11, `timeout-minutes: 30`, `pip install -e .`
- 수동 실행(`workflow_dispatch`)할 수 있고, 다른 브랜치에서 실수로 실행하지 않도록 `jobs.<job>.if`로 main에서만 실행한다.
- 예약 시간대는 `America/New_York`이다(서머타임 자동 적용).

| 워크플로 | 자동 실행 | 권한 |
|---|---|---|
| `collect.yaml` | 매주 토요일 20:00 | `contents: write`(CSV 커밋), `actions: write`(deploy 실행) |
| `deploy.yaml` | collect가 CSV 변경을 커밋했을 때 | `contents: read`, `pages: write`, `id-token: write` |
| `validate_csv.yaml` | 매주 일요일 22:00 | `contents: read`, `issues: write`(이슈 생성·댓글) |

## 2. 수집(collect.yaml)
1. `run_incremental_pipeline` 실행. 실패하면 커밋과 배포를 하지 않는다.
2. `git status --porcelain -- data/`로 CSV 변경 확인. 변경이 없으면 수동 실행이어도 여기서 끝난다.
3. CSV 커밋 및 push(`data: update Treasury yield data`)
4. `gh workflow run deploy.yaml --ref main` 실행. `GITHUB_TOKEN`으로 push한 커밋은 다른 워크플로를 트리거하지 않아 직접 실행한다.

토요일에 실행하는 이유: 뉴욕 기준 토·일에는 새 데이터가 나오지 않아, 실패해도 대응할 시간이 있다(이슈 #15).

## 3. 배포(deploy.yaml)
1. `generate_visualizations`로 HTML 문자열 생성
2. HTML이 비어 있지 않고 `<html`, `plotly`를 포함하는지 확인. 아니면 배포를 중단한다.
3. `html/yield_curve.html`, `html/yield_spread.html`로 저장
4. 저장소의 `html/index.html`과 함께 `html/`을 GitHub Pages에 배포

- 수동 실행하면 CSV 변경 여부와 관계없이 배포한다.
- `concurrency: pages`로 동시 배포를 막고, 진행 중인 배포는 취소하지 않는다.

## 4. 저장된 CSV 검증(validate_csv.yaml)
1. `validate_csv` 실행. 검사 항목은 [적재 문서 4장](data_csv_loading_strategy.md#4-검증-단계)에 있다.
2. 실패하면 `csv-validation` 라벨이 붙은 열린 이슈를 찾아 댓글을 달고, 없으면 이슈를 만든다. 본문은 검증 출력과 실행 로그 링크다.
   - 제목이 바뀌어도 찾을 수 있도록 라벨로 찾는다. 라벨이 없으면 만든다.
3. 이슈로 알린 뒤에도 워크플로는 실패로 표시된다.

예약 실행이 늦어져도 수집 전의 CSV를 검사하지 않도록 토요일 수집과 26시간 간격을 둔다.
