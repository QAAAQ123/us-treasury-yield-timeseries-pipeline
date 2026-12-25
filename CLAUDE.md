# CLAUDE.md

미 재무부 금리 XML을 수집해 CSV로 적재하고, 금리·스프레드 차트를 GitHub Pages에 배포하는 배치 파이프라인. 주석·문서·이슈는 한국어로 쓴다.

```bash
source .venv/bin/activate && python -m pip install -e ".[dev]"
pytest                  # unit만 (-m integration / -m e2e는 실제 서버 호출)
ruff check . && ruff format --check .
```

CRITICAL: `data/mart/` CSV는 collect 봇이 커밋하는 운영 데이터다. 손으로 고치지 않는다. 로컬에서 적재 파이프라인을 실행하면 덮어써진다.

CRITICAL: 코드 동작을 바꾸면 `docs/`도 고친다. 현재 동작만 적고, 같은 내용은 한 문서에만 두고 나머지는 링크한다. 상단의 최종 수정일을 바꾼다.

- README는 프로젝트 소개다. `docs/`와 겹쳐도 줄이지 않는다.
- 실행 순서는 `docs/feature/pipeline_flow_detail.md`, 워크플로는 `docs/feature/deploy_strategy.md`, 용어는 `docs/data_glossary.md`를 본다.
- 커밋: Conventional Commits, 설명은 한국어
- 브랜치: `<타입>/<이슈번호>-<설명>`, 이슈가 없으면 번호 생략
