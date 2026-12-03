#!/usr/bin/env bash
# Claude가 git commit을 실행하기 직전에 ruff format / ruff check --fix를 실행한다.
# - 자동 수정할 수 없는 lint 오류가 남으면 커밋을 막는다(exit 2).
# - ruff가 이미 스테이징된 파일을 수정하면, 수정분이 커밋에서 빠지지 않도록
#   커밋을 막고 다시 git add 하도록 안내한다(exit 2).
set -u

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

RUFF="./.venv/bin/ruff"
[ -x "$RUFF" ] || RUFF="ruff"

# ruff 실행 전 스테이징된 파일의 작업 트리 해시 기록
declare -A before
while IFS= read -r f; do
  [ -f "$f" ] && before["$f"]=$(git hash-object -- "$f")
done < <(git diff --cached --name-only --diff-filter=ACMR)

"$RUFF" format . >&2

if ! "$RUFF" check . --fix >&2; then
  echo "ruff check에서 자동 수정할 수 없는 오류가 남아 커밋을 중단했습니다. 오류를 고친 뒤 다시 커밋하세요." >&2
  exit 2
fi

changed=()
for f in "${!before[@]}"; do
  [ "$(git hash-object -- "$f")" != "${before[$f]}" ] && changed+=("$f")
done

if [ ${#changed[@]} -gt 0 ]; then
  echo "ruff가 스테이징된 파일을 수정해 커밋을 중단했습니다: ${changed[*]}" >&2
  echo "diff를 확인하고 해당 파일을 다시 git add 한 뒤 커밋하세요." >&2
  exit 2
fi

exit 0
