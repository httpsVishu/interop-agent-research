#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate 2>/dev/null || source ../agent-interop-bench/.venv/bin/activate
export PYTHONUNBUFFERED=1
docker ps -q --filter ancestor=interop-bench | xargs -r docker kill
git -C ../pjrmi worktree prune
docker run --rm -v "$PWD/.worktrees:/w" interop-bench bash -c 'rm -rf /w/*'
for i in $(seq 1 60); do
  python -m interop_bench.auto runall --repo ../pjrmi --trials "${TRIALS:-1}"
  rc=$?
  if [ $rc -eq 0 ]; then echo "== loop finished $(date)"; break
  elif [ $rc -eq 2 ]; then echo "stopped by the API, sleeping 40 minutes (round $i) $(date)"; sleep 2400
  else echo "crashed with code $rc"; break; fi
done >> logs/loop.log 2>&1
