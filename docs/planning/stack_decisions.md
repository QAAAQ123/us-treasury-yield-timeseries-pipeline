# 기술 스택 선택 이유

- 최종 수정일: 2026-12-25

용도는 [README](../../README.md#기술-스택)에 있고, 여기에는 대안 대신 고른 이유만 적는다.

| 선택 | 대안 | 고른 이유 |
|---|---|---|
| pandas | Polars, Modin | 데이터가 작아 병렬·분산 처리로 성능을 높일 필요가 없다 |
| requests | httpx, urllib | 비동기나 HTTP/2가 필요 없고, urllib보다 코드가 간결하다 |
| Plotly | Matplotlib, Tableau | Matplotlib은 인터랙티브 기능이 제한적이고, Tableau는 Python 코드로 HTML을 만들어 배포하기에 더 복잡하다 |
| pytest | unittest | 문법이 간결하고 플러그인이 다양하다 |
| Ruff | Flake8, Black | 린터와 포매터를 따로 조합하지 않아도 된다 |
| GitHub Actions | Apache Airflow | 작업 단계와 의존성이 단순해 별도 오케스트레이션 환경을 운영할 필요가 없다 |
| GitHub Pages | 별도 웹 호스팅 | 서버를 운영하지 않아도 되고 GitHub Actions와 연결하기 쉽다 |

JupyterLab은 탐색과 실험에만 쓰고, 파이프라인 코드는 Python 모듈로 둔다.
