#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
if [ -f .venv/bin/activate ]; then source .venv/bin/activate
elif [ -f ../agent-interop-bench/.venv/bin/activate ]; then source ../agent-interop-bench/.venv/bin/activate; fi
export PYTHONUNBUFFERED=1
mkdir -p logs
MUTANTS=${MUTANTS:-6}
{
  echo "== preflight $(date)"
  python -m interop_bench.auto preflight --repo ../pjrmi || { echo "preflight failed, fix the PROBLEM lines and rerun"; exit 1; }
  echo "== making tasks $(date)"
  python -m interop_bench.auto mutate --repo ../pjrmi --mutants "$MUTANTS" --attempts 45 || { echo "task making failed"; exit 1; }
  ls tasks/mut_*.json > /dev/null 2>&1 || { echo "no tasks were made"; exit 1; }
  echo "== running the agent $(date)"
  for i in $(seq 1 40); do
    python -m interop_bench.auto runall --repo ../pjrmi --trials 1
    rc=$?
    if [ $rc -eq 0 ]; then break
    elif [ $rc -eq 2 ]; then echo "stopped by the API, sleeping 40 minutes (round $i) $(date)"; sleep 2400
    else echo "crashed with code $rc, see the traceback above"; break; fi
  done
  echo "== report $(date)"
  python -m interop_bench.cli report
  python -m interop_bench.auto pairs
  echo "== finished $(date)"
} 2>&1 | tee -a logs/overnight.log
