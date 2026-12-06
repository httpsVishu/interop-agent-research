#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate || exit 1
export PYTHONUNBUFFERED=1
export BENCH_MAX_STEPS=60 BENCH_KEEP_OUTPUTS=10 BENCH_MAX_CONTEXT_CHARS=80000
mkdir -p logs .worktrees results/checkpoints
exec >> logs/lite.log 2>&1
echo "== job started $(date)"
docker info > /dev/null 2>&1 || { echo "Docker is not running, open Docker Desktop and restart this job"; exit 1; }
if pgrep -f "scripts/loop.sh|scripts/stronger.sh|interop_bench.auto" > /dev/null; then
  echo "another job is running, stop it first"; exit 1
fi
sed -i "s#^BENCH_MODEL=.*#BENCH_MODEL=gemini-flash-lite-latest#" .env
docker ps -q --filter ancestor=interop-bench | xargs -r docker kill
git -C ../pjrmi worktree prune
docker run --rm -v "$PWD/.worktrees:/w" interop-bench bash -c 'rm -rf /w/*'

run_all() {
  local trials=$1 max=$2
  for i in $(seq 1 "$max"); do
    python -m interop_bench.auto runall --repo ../pjrmi --trials "$trials"
    rc=$?
    if [ $rc -eq 0 ]; then return 0
    elif [ $rc -eq 2 ]; then echo "stopped by the API, sleeping 40 minutes (round $i of $max) $(date)"; sleep 2400
    else echo "crashed with code $rc"; return 1; fi
  done
  return 1
}

if [ ! -f logs/phase1.done ]; then
  echo "== phase 1 new setting on the existing tasks $(date)"
  run_all 3 40 || { echo "phase 1 did not finish"; exit 1; }
  touch logs/phase1.done
fi
if [ ! -f logs/phase2.done ]; then
  echo "== phase 2 planting bugs $(date)"
  python -m interop_bench.auto mutate --repo ../pjrmi --mutants 14 --attempts 45 || echo "planting stopped early, continuing with the tasks that exist"
  touch logs/phase2.done
fi
echo "tasks now $(ls tasks/mut_*.json 2>/dev/null | wc -l)"
echo "== phase 3 new tasks under the new setting $(date)"
run_all 1 40 || { echo "phase 3 did not finish"; exit 1; }
echo "== all done $(date)"
