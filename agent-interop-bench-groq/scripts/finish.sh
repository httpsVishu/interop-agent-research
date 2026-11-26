#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
if [ -f .venv/bin/activate ]; then source .venv/bin/activate
elif [ -f ../agent-interop-bench/.venv/bin/activate ]; then source ../agent-interop-bench/.venv/bin/activate; fi
export PYTHONUNBUFFERED=1
{
  echo "== waiting for the agent runs to finish $(date)"
  until grep -q "== finished" logs/overnight.log 2>/dev/null; do sleep 120; done
  echo "== checking that every task is stable on clean code $(date)"
  python -m interop_bench.cli validate --repo ../pjrmi --only mut_
  echo "== pairs"
  python -m interop_bench.auto pairs
  echo "== analysis $(date)"
  PYTHONPATH=. python scripts/analyze.py
  echo "== all done $(date)"
} > logs/finish.log 2>&1
