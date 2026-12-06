"""The single entry point. Run with  python -m interop_bench.cli <command>"""
import argparse
import json
import re
import time

import subprocess
from pathlib import Path

from . import config, llm, report
from .agent import run_agent
from .miner import mine
from .sandbox import Sandbox
from .schema import Task
from .scoring import score


def cmd_check_key(a):
    r = llm.chat(a.model, [{"role": "user", "content": "Reply with the single word OK."}])
    print(r.choices[0].message.content)

def cmd_mine(a):
    mine(a.repo, limit=a.limit, max_src_files=a.max_src_files,
         max_gold_lines=a.max_gold_lines, grep=not a.any_commit)


def cmd_validate(a):
    """Proves each task is fair. Base plus real tests must FAIL, base plus gold fix must PASS."""
    for path in sorted(config.TASKS_DIR.glob("*.json")):
        task = Task.load(path)
        if a.only and a.only not in task.id:
            continue
        if not task.is_ready():
            print("skip (fill in FILL_ME fields first)", task.id)
            continue
        with Sandbox(a.repo, task) as sb:
            fails_before, _ = score(sb)
            if task.injection_patch:
                sb.revert_injection()
            else:
                sb.apply_patch(task.gold_patch)
            passes_after, out = score(sb)
        task.validated = (not fails_before) and passes_after
        task.save(path)
        reason = "" if task.validated else (
            "tests already pass before the fix" if fails_before
            else "gold fix does not pass\n" + out[-600:])
        print("OK " if task.validated else "BAD", task.id, reason)


def run_one(repo, task, model, trial, max_steps):
    t0 = time.time()
    with Sandbox(repo, task) as sb:
        if task.setup_cmd:
            sb.exec(task.setup_cmd, timeout=config.TEST_TIMEOUT)
        ckpt = config.RESULTS_DIR / "checkpoints" / re.sub(r"[^\w.-]", "_", model) / f"{task.id}_t{trial}.json"
        meta = run_agent(sb, model, max_steps, ckpt)
        n_lines, files, diff = sb.source_diff()
        passed, test_out = score(sb)
        ckpt.unlink(missing_ok=True)
    if passed:
        status = "resolved"
    elif meta["stop_reason"] == "tool_errors":
        status = "tool_error"
    elif meta["stop_reason"] == "step_limit":
        status = "step_limit"
    elif n_lines == 0:
        status = "no_patch"
    else:
        status = "unresolved"
    tpath = config.TRANSCRIPTS_DIR / model / f"{task.id}_t{trial}.json"
    tpath.parent.mkdir(parents=True, exist_ok=True)
    tpath.write_text(json.dumps({"transcript": meta["transcript"], "diff": diff,
                                 "test_output_tail": test_out}, indent=2))
    return {"task": task.id, "category": task.category, "model": model,
            "trial": trial, "status": status, "resolved": passed,
            "steps": meta["steps"], "bad_calls": meta["bad_calls"], "max_steps": max_steps, "keep_outputs": config.KEEP_OUTPUTS, "stop_reason": meta["stop_reason"],
            "patch_lines": n_lines, "files_changed": files,
            "tokens_in": meta["tokens_in"], "tokens_out": meta["tokens_out"],
            "secs": round(time.time() - t0),
            "origin": task.origin,
            "transcript": str(tpath.relative_to(config.ROOT))}

def cmd_list(a):
    for p in sorted(config.TASKS_DIR.glob("*.json")):
        t = Task.load(p)
        files = [l[6:] for l in t.gold_patch.splitlines() if l.startswith("+++ b/")]
        first = t.issue.splitlines()[0][:70] if t.issue else ""
        print(f"{t.id:<22} {t.origin:<9} gold_lines={len(t.gold_patch.splitlines()):<4} "
              f"ready={t.is_ready()} validated={t.validated}")
        print(f"    {first}")
        print(f"    fix touches {', '.join(files)}")

def cmd_run(a):
    tasks = []
    for p in sorted(config.TASKS_DIR.glob("*.json")):
        t = Task.load(p)
        if not t.is_ready() or (not t.validated and not a.include_unvalidated):
            continue
        if a.category and t.category != a.category:
            continue
        tasks.append(t)
    if a.limit:
        tasks = tasks[:a.limit]
    config.RESULTS_DIR.mkdir(exist_ok=True)
    rf = config.RESULTS_DIR / (re.sub(r"[^\w.-]", "_", a.model) + ".jsonl")
    done = set()
    if rf.exists():   # resume support, finished runs are never repeated
        for line in rf.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["task"], r["trial"]))
    for task in tasks:
        for trial in range(a.trials):
            if (task.id, trial) in done:
                continue
            try:
                row = run_one(a.repo, task, a.model, trial, a.max_steps)
            except RuntimeError as e:
                print("Stopping early.", e, "Rerun the same command later to resume.")
                return
            with rf.open("a") as f:
                f.write(json.dumps(row) + "\n")
            print(row["task"], "trial", trial, row["status"], "steps", row["steps"])

def cmd_make_synthetic(a):
    base = subprocess.run(["git", "rev-parse", a.base], cwd=a.repo,
                          capture_output=True, text=True).stdout.strip()
    Task(id=a.id, base_commit=base, fix_commit="", category=a.category,
         issue=Path(a.issue_file).read_text().strip(),
         test_files=[], test_patch="", gold_patch="",
         test_cmd=a.test_cmd, setup_cmd=a.setup_cmd, run_hint=a.run_hint,
         injection_patch=Path(a.patch_file).read_text(), origin="synthetic",
         notes="planted bug").save(config.TASKS_DIR / f"{a.id}.json")
    print("wrote", a.id)

def build_parser():
    p = argparse.ArgumentParser(prog="interop_bench")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("check-key")
    s.add_argument("--model", default=config.DEFAULT_MODEL)
    s.set_defaults(fn=cmd_check_key)

    s = sub.add_parser("mine")
    s.add_argument("--repo", required=True)
    s.add_argument("--limit", type=int, default=400)
    s.add_argument("--max-src-files", type=int, default=3)
    s.add_argument("--max-gold-lines", type=int, default=150)
    s.add_argument("--any-commit", action="store_true")
    s.set_defaults(fn=cmd_mine)

    s = sub.add_parser("validate")
    s.add_argument("--repo", required=True)
    s.add_argument("--only", default="")
    s.set_defaults(fn=cmd_validate)

    s = sub.add_parser("run")
    s.add_argument("--repo", required=True)
    s.add_argument("--model", default=config.DEFAULT_MODEL)
    s.add_argument("--trials", type=int, default=1)
    s.add_argument("--max-steps", type=int, default=config.MAX_STEPS)
    s.add_argument("--category", default="")
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--include-unvalidated", action="store_true")
    s.set_defaults(fn=cmd_run)

    s = sub.add_parser("report")
    s.set_defaults(fn=lambda a: report.main())

    s = sub.add_parser("list")
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("make-synthetic")
    s.add_argument("--repo", required=True)
    s.add_argument("--id", required=True)
    s.add_argument("--category", default="cross")
    s.add_argument("--base", default="HEAD")
    s.add_argument("--patch-file", required=True)
    s.add_argument("--issue-file", required=True)
    s.add_argument("--test-cmd", required=True)
    s.add_argument("--setup-cmd", default="")
    s.add_argument("--run-hint", required=True)
    s.set_defaults(fn=cmd_make_synthetic)

    return p

if __name__ == "__main__":
    args = build_parser().parse_args()
    args.fn(args)