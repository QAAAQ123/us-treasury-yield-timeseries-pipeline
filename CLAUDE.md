# CLAUDE.md

미 재무부 금리 XML을 수집해 CSV로 적재하고, 스프레드 차트를 GitHub Pages에 배포하는 배치 파이프라인. 주석·문서·이슈는 한국어로 쓴다.

```bash
source .venv/bin/activate && python -m pip install -e ".[dev]"
pytest                  # unit만 (-m integration / -m e2e는 실제 서버 호출)
ruff check . && ruff format --check .
```

CRITICAL: `data/mart/` CSV는 collect 봇이 커밋하는 운영 데이터다. 직접 수정하지 않는다. 로컬에서 파이프라인을 실행하면 덮어써진다.

CRITICAL: 코드 동작을 바꾸면 `docs/`를 갱신한다. 항목이 늘어나기만 하면 기존 목록·문장에 그냥 추가한다. 기존 동작이 바뀔 때만 기존 내용을 지우지 않고 `과거(~날짜)` / `현재(날짜~, 이슈 #N)`로 나눠 덧붙인다. 두 경우 모두 상단에 수정일을 추가한다. 용어가 생기거나 바뀌면 `docs/data_glossary.md`도 갱신한다.

- 워크플로: collect(매주 토요일 증분 적재 → deploy 실행), deploy(Pages 배포), validate_csv(매주 일요일 저장된 CSV 검증, 실패 시 이슈), ci(PR마다 ruff·unit·integration), e2e(매주 수요일)
- 커밋: Conventional Commits, 설명은 한국어
- 브랜치: `feat/<설명>`, `fix/<이슈번호>-<설명>`
