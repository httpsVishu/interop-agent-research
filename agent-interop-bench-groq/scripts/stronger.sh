#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate || exit 1
export PYTHONUNBUFFERED=1
mkdir -p logs .worktrees results/checkpoints
exec >> logs/stronger.log 2>&1
echo "== job started $(date)"
docker info > /dev/null 2>&1 || { echo "Docker is not running, open Docker Desktop and restart this job"; exit 1; }
if pgrep -f "scripts/loop.sh" > /dev/null || pgrep -f "interop_bench.auto" > /dev/null; then
  echo "another job is running, stop it first"; exit 1
fi
docker ps -q --filter ancestor=interop-bench | xargs -r docker kill
git -C ../pjrmi worktree prune
docker run --rm -v "$PWD/.worktrees:/w" interop-bench bash -c 'rm -rf /w/*'

STRONGFILE=logs/strong_model.txt

run_all() {
  local max=${1:-40}
  for i in $(seq 1 "$max"); do
    python -m interop_bench.auto runall --repo ../pjrmi --trials 1
    rc=$?
    if [ $rc -eq 0 ]; then return 0
    elif [ $rc -eq 2 ]; then echo "stopped by the API, sleeping 40 minutes (round $i of $max) $(date)"; sleep 2400
    else echo "crashed with code $rc"; return 1; fi
  done
  echo "gave up after $max rounds, will come back to this later"
  return 1
}

pick_strong() {
  local only="gemini-3.8-flash,gemini-3.7-flash"
  [ -s "$STRONGFILE" ] && only=$(cat "$STRONGFILE")
  PICKED=""
  for round in $(seq 1 12); do
    rm -f /tmp/picked_model
    ONLY=$only python ~/apidiag.py
    PICKED=$(cat /tmp/picked_model 2>/dev/null)
    if [ -n "$PICKED" ]; then echo "$PICKED" > "$STRONGFILE"; return 0; fi
    echo "no stronger model answered (round $round), waiting 30 minutes $(date)"
    sleep 1800
  done
  return 1
}

strong_phase() {
  if pick_strong; then
    sed -i "s#^BENCH_MODEL=.*#BENCH_MODEL=$PICKED#" .env
    echo "using $PICKED"
    run_all "$1"
  else
    echo "the stronger models never answered, skipping this phase"
  fi
}

echo "== phase 1 stronger model on the tasks that exist $(date)"
strong_phase 6
echo "== phase 2 planting bugs $(date)"
python -m interop_bench.auto mutate --repo ../pjrmi --mutants 14 --attempts 45 || echo "planting stopped early, continuing with the tasks that exist"
echo "tasks now $(ls tasks/mut_*.json 2>/dev/null | wc -l)"
echo "== phase 3 stronger model on the remaining tasks $(date)"
strong_phase 40
echo "== phase 4 flash-lite on the new tasks $(date)"
sed -i "s#^BENCH_MODEL=.*#BENCH_MODEL=gemini-flash-lite-latest#" .env
echo "using gemini-flash-lite-latest"
run_all 40
echo "== all done $(date)"
