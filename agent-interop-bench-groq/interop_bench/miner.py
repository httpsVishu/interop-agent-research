"""Scans PJRmi's git history for bug-fix commits that also changed tests.
These become candidate tasks. You then curate them by hand."""
import re
import subprocess
from pathlib import Path

from . import config
from .schema import Task

TEST_RE = re.compile(
    r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|Tests?\.java$|/src/test/")


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True).stdout


def categorize(files):
    py = any(f.endswith(".py") for f in files)
    jv = any(f.endswith(".java") for f in files)
    if py and jv:
        return "cross"
    return "java" if jv else "python" if py else "other"


def mine(repo, limit=400, max_src_files=3, max_gold_lines=150, grep=True):
    config.TASKS_DIR.mkdir(exist_ok=True)
    repo = str(Path(repo).resolve())
    args = ["log", "--no-merges", "--format=%H"]
    if grep:   # grep=False accepts any commit that changes source and tests together
        args += ["-i", "-E", "--grep=fix|bug|regression"]
    shas = git(repo, *args).split()[:limit]
    counts = {}
    for sha in shas:
        files = git(repo, "show", "--name-only", "--format=", sha).split()
        tests = [f for f in files if TEST_RE.search(f)]
        src = [f for f in files if f not in tests]
        # Small, focused fixes with tests make the cleanest tasks.
        if not tests or not src or len(src) > max_src_files:
            continue
        cat = categorize(src)
        if cat == "other":
            continue
        base = git(repo, "rev-parse", sha + "^").strip()
        if not base:
            continue
        gold = git(repo, "diff", base, sha, "--", *src)
        tpatch = git(repo, "diff", base, sha, "--", *tests)
        if "Binary files" in gold + tpatch or "GIT binary patch" in gold + tpatch:
            continue
        if len(gold.splitlines()) > max_gold_lines:
            continue
        out = config.TASKS_DIR / f"{cat}_{sha[:7]}.json"
        if out.exists():
            continue   # never overwrite a task you already edited by hand
        Task(id=f"{cat}_{sha[:7]}", base_commit=base, fix_commit=sha, category=cat,
             issue=git(repo, "show", "-s", "--format=%B", sha).strip(),
             test_files=tests, test_patch=tpatch, gold_patch=gold,
             notes="REWRITE the issue as a plain bug report before use").save(out)
        counts[cat] = counts.get(cat, 0) + 1
    print("new candidates", counts)