"""Automation layer. preflight checks and repairs the setup. mutate plants bugs and
keeps the ones an existing test catches. runall runs the agent on every task and can
be resumed. pairs compares the same bug seen through different tests."""
import argparse
import hashlib
import json
import random
import re
import shlex
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import openai

from . import config, llm, report, tools
from .sandbox import Sandbox, sh
from .schema import Task

SETUP = "./gradlew --offline -q :python:buildExt"
PY_CMD = "COLUMNS=220 ./gradlew --offline :python:test"
JAVA_CMD = "./gradlew --offline :java:test"
MUTATION_TIMEOUT = 600
MAX_FAILING = 6
RUN_HINT = ("Rebuild with ./gradlew --offline -q :python:buildExt. Java sources are under "
            "java/src/main and Python sources under python/pjrmi. Python tests run from the "
            "python folder with PYTHONPATH=. python3 -m pytest. Java tests run with "
            "./gradlew --offline :java:test --tests CLASS.METHOD.")
TARGET_FILES = [
    "java/src/main/java/com/deshaw/python/PythonUnpickle.java",
    "java/src/main/java/com/deshaw/python/PythonPickle.java",
    "python/pjrmi/_util.py",
    "python/pjrmi/__init__.py",
]
JAVA_COND = re.compile(r"^\s*(\}\s*else\s+)?(if|while)\s*\(")
PY_COND = re.compile(r"^\s*(if|elif|while)\b.*:\s*(#.*)?$")


# ---------- bug planting ----------
def variants(rel, line):
    """Small edits of one condition line. Empty for lines that are not conditions."""
    java = rel.endswith(".java")
    if not (JAVA_COND if java else PY_COND).match(line):
        return []
    swaps = [(" > ", " >= "), (" >= ", " > "), (" < ", " <= "), (" <= ", " < "),
             (" == ", " != "), (" != ", " == ")]
    swaps += ([(" && ", " || "), (" || ", " && ")] if java
              else [(" and ", " or "), (" or ", " and ")])
    out = [line.replace(a, b, 1) for a, b in swaps if a in line]
    m = re.search(r"(?<![\w.\"'])(\d+)(?![\w.\"'])", line)
    if m:
        out.append(line[:m.start()] + str(int(m.group(1)) + 1) + line[m.end():])
    return [v for v in out if v != line]


def mut_key(rel, idx, new):
    return hashlib.sha1(f"{rel}:{idx}:{new}".encode()).hexdigest()[:7]


def candidates(sb, seed):
    """Shuffled candidates, interleaved so every target file gets a fair share."""
    rng = random.Random(seed)
    pools = []
    for rel in TARGET_FILES:
        f = sb.path / rel
        if not f.exists():
            continue
        items = [(rel, i, new) for i, line in enumerate(f.read_text().split("\n"))
                 for new in variants(rel, line)]
        rng.shuffle(items)
        pools.append(items)
    ordered = []
    while any(pools):
        for pool in pools:
            if pool:
                ordered.append(pool.pop())
    return ordered


# ---------- running tests ----------
def parse_pytest(out):
    return [(m.group(1), (m.group(2) or "").strip()[:160])
            for m in re.finditer(r"^FAILED (\S+)(?: - (.*))?$", out, re.M)]


def parse_junit(folder):
    found = []
    for f in Path(folder).glob("*.xml"):
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        for tc in root.iter("testcase"):
            node = tc.find("failure")
            if node is None:
                node = tc.find("error")
            if node is None:
                continue
            name = (tc.get("name") or "").replace("()", "")
            msg = (node.get("message") or "").replace("\n", " ")[:160]
            found.append((f'{tc.get("classname")}.{name}', msg))
    return found


def evaluate(sb, verbose=False):
    """Build, run the Python suite, run the Java suite. Returns (status, py failures, java failures)."""
    t = MUTATION_TIMEOUT
    code, out = sb.exec(SETUP, timeout=t)
    if code == 124:
        return "timeout", [], []
    if code != 0:
        if verbose:
            print("BUILD OUTPUT TAIL\n" + out[-1500:], flush=True)
        return "build_fail", [], []
    code, out = sb.exec(PY_CMD, timeout=t)
    if code == 124:
        return "timeout", [], []
    py = parse_pytest(out)
    if code != 0 and not py:
        if verbose:
            print("PYTEST OUTPUT TAIL\n" + out[-1500:], flush=True)
        return "broken", [], []
    sb.exec("rm -rf java/build/test-results", timeout=60)
    code, out = sb.exec(JAVA_CMD, timeout=t)
    if code == 124:
        return "timeout", [], []
    jv = parse_junit(sb.path / "java/build/test-results/test")
    if code != 0 and not jv:
        if verbose:
            print("JAVA OUTPUT TAIL\n" + out[-1500:], flush=True)
        return "broken", [], []
    return "ok", py, jv


def baseline_failures(sb):
    """Run the clean code twice. Tests that fail either time are excluded from every task."""
    failing = set()
    for n in (1, 2):
        print(f"baseline run {n} of 2 on clean code, a few minutes each", flush=True)
        status, py, jv = evaluate(sb, verbose=True)
        if status != "ok":
            print("baseline status", status, flush=True)
            return None
        for i, m in py + jv:
            if i not in failing:
                print("fails on clean code", i, m, flush=True)
            failing.add(i)
    if len(failing) > 15:
        print("Too many failures on clean code. The environment is unstable, fix it first.", flush=True)
        return None
    print("baseline done, excluded tests", len(failing), flush=True)
    return failing


def build_task(base, rel, idx, old, new, diff, tlang, failed):
    fault = "java" if rel.endswith(".java") else "python"
    cat = "cross" if fault != tlang else fault
    shown = "\n".join(f"- {i}" + (f" ({m})" if m else "") for i, m in failed[:4])
    issue = ("Since a recent change the project's test suite fails. The failing tests are\n"
             + shown + "\nFind the defect in the source code and fix it. Do not change tests.")
    if tlang == "python":
        cmd = ("cd python && PYTHONPATH=. python3 -m pytest "
               + " ".join(shlex.quote(i) for i, _ in failed) + " -x -q -p no:cacheprovider")
    else:
        cmd = JAVA_CMD + " " + " ".join("--tests " + shlex.quote(i) for i, _ in failed)
    return Task(id=f"mut_{mut_key(rel, idx, new)}_{tlang}test", base_commit=base,
                fix_commit="", category=cat, issue=issue, test_files=[], test_patch="",
                gold_patch="", test_cmd=cmd, setup_cmd=SETUP, run_hint=RUN_HINT,
                injection_patch=diff, origin="synthetic",
                notes=f"fault {fault} {rel}:{idx + 1} ; {old.strip()} -> {new.strip()} ; tests {tlang}")


def confirm(sb, task, tlang):
    """Rerun only the failing tests on the mutant. Guards against flaky tests."""
    sb.exec("rm -rf java/build/test-results", timeout=60)
    code, out = sb.exec(task.test_cmd, timeout=MUTATION_TIMEOUT)
    if code in (0, 124):
        return False
    if tlang == "python":
        return re.search(r"\d+ failed", out) is not None
    return len(parse_junit(sb.path / "java/build/test-results/test")) > 0


def try_candidate(sb, base, rel, idx, new, base_fail):
    path = sb.path / rel
    original = path.read_text()
    lines = original.split("\n")
    old = lines[idx]
    lines[idx] = new
    path.write_text("\n".join(lines))
    made = []
    try:
        status, py, jv = evaluate(sb)
        if status == "timeout":
            return "restart", made, status, 0, 0
        if status != "ok":
            return "next", made, status, 0, 0
        py = [x for x in py if x[0] not in base_fail]
        jv = [x for x in jv if x[0] not in base_fail]
        diff = sh(["git", "diff", "--", rel], cwd=sb.path).stdout
        for tlang, failed in (("python", py), ("java", jv)):
            if not 1 <= len(failed) <= MAX_FAILING:
                continue
            task = build_task(base, rel, idx, old, new, diff, tlang, failed)
            if not confirm(sb, task, tlang):
                continue
            task.validated = True
            task.save(config.TASKS_DIR / f"{task.id}.json")
            made.append(task.id)
        return "next", made, "ok", len(py), len(jv)
    finally:
        path.write_text(original)


# ---------- commands ----------
def cmd_mutate(a):
    repo = Path(a.repo).resolve()
    base = sh(["git", "rev-parse", "HEAD"], cwd=repo).stdout.strip()
    config.TASKS_DIR.mkdir(exist_ok=True)
    log = config.ROOT / "mutation_log.json"
    tried = set(json.loads(log.read_text())) if log.exists() else set()
    made = {p.stem.split("_")[1] for p in config.TASKS_DIR.glob("mut_*.json")}
    task0 = Task(id="mutbase", base_commit=base, fix_commit="", category="x", issue="",
                 test_files=[], test_patch="", gold_patch="")
    attempts, restart = 0, True
    while restart and len(made) < a.mutants and attempts < a.attempts:
        restart = False
        with Sandbox(repo, task0) as sb:
            base_fail = baseline_failures(sb)
            if base_fail is None:
                raise SystemExit("The clean code is not stable enough. Read the lines above.")
            for rel, idx, new in candidates(sb, a.seed):
                if len(made) >= a.mutants or attempts >= a.attempts:
                    break
                key = mut_key(rel, idx, new)
                if key in tried:
                    continue
                tried.add(key)
                attempts += 1
                verdict, ids, status, npy, njv = try_candidate(sb, base, rel, idx, new, base_fail)
                log.write_text(json.dumps(sorted(tried)))
                print(f"attempt {attempts} {rel.split('/')[-1]}:{idx + 1} {status} "
                      f"python failures {npy} java failures {njv} tasks {ids}", flush=True)
                if ids:
                    made.add(key)
                if verdict == "restart":
                    restart = True
                    break
    counts = {}
    for p in config.TASKS_DIR.glob("mut_*.json"):
        c = Task.load(p).category
        counts[c] = counts.get(c, 0) + 1
    print("tasks by category", counts, flush=True)


def cmd_runall(a):
    from .cli import run_one
    items = []
    for p in sorted(config.TASKS_DIR.glob("*.json")):
        t = Task.load(p)
        if t.validated and t.is_ready():
            items.append((p, t))
    if not items:
        raise SystemExit("No ready tasks. Run mutate first.")
    config.RESULTS_DIR.mkdir(exist_ok=True)
    rf = config.RESULTS_DIR / (re.sub(r"[^\w.-]", "_", a.model) + ".jsonl")
    done = set()
    if rf.exists():
        for line in rf.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["task"], r["trial"]))
    for trial in range(a.trials):
        for p, t in items:
            if (t.id, trial) in done or not t.validated:
                continue
            try:
                row = run_one(a.repo, t, a.model, trial, a.max_steps)
            except RuntimeError as e:
                if "kept failing" in str(e):
                    print("Stopped by the API.", str(e)[:300], flush=True)
                    raise SystemExit(2)
                raise
            if row["resolved"] and row["patch_lines"] == 0:
                t.validated = False          # passes with no edit, so the task is invalid
                t.save(p)
                print("invalid task, dropped", t.id, flush=True)
                continue
            with rf.open("a") as f:
                f.write(json.dumps(row) + "\n")
            print(t.id, "trial", trial, row["status"], "steps", row["steps"],
                  "bad calls", row.get("bad_calls", 0), flush=True)
    print("all runs done", flush=True)


def cmd_pairs(a):
    table = {}
    for r in report.load_rows():
        parts = r["task"].split("_")
        if parts[0] == "mut":
            table.setdefault(parts[1], {}).setdefault(parts[2], []).append(bool(r["resolved"]))

    def cell(v):
        return f"{sum(v)}/{len(v)}" if v else "-"
    print("| mutant | fault | python test entry | java test entry |")
    print("|---|---|---|---|")
    for h, d in sorted(table.items()):
        info = ""
        for lang in ("pythontest", "javatest"):
            f = config.TASKS_DIR / f"mut_{h}_{lang}.json"
            if f.exists():
                info = Task.load(f).notes.split(" ; ")[0]
        print(f"| {h} | {info} | {cell(d.get('pythontest'))} | {cell(d.get('javatest'))} |")


def cmd_preflight(a):
    ok = True

    def bad(msg):
        nonlocal ok
        ok = False
        print("PROBLEM", msg, flush=True)

    import os
    if not os.getenv("LLM_API_KEY"):
        bad("LLM_API_KEY is missing in .env")
    if not config.LLM_BASE_URL.rstrip("/").endswith("/v1"):
        bad("LLM_BASE_URL should end in /v1 and sit on its own line in .env")
    if sh(["docker", "info"]).returncode:
        bad("Docker is not running. Open Docker Desktop and wait for Engine running.")
        raise SystemExit(1)
    if sh(["docker", "image", "inspect", config.DOCKER_IMAGE]).returncode:
        bad(f"Docker image {config.DOCKER_IMAGE} is missing. Rebuild it with docker build -t interop-bench docker/")
    repo = Path(a.repo).resolve()
    if not (repo / ".git").exists():
        bad(f"{repo} is not the PJRmi repo")
    for cid in sh(["docker", "ps", "-q", "--filter", f"ancestor={config.DOCKER_IMAGE}"]).stdout.split():
        sh(["docker", "kill", cid])
    config.WORKTREES_DIR.mkdir(exist_ok=True)
    sh(["docker", "run", "--rm", "-v", f"{config.WORKTREES_DIR}:/w", config.DOCKER_IMAGE,
        "bash", "-c", "rm -rf /w/*"])
    sh(["git", "worktree", "prune"], cwd=repo)
    sh(["docker", "run", "--rm", "-v", f"{repo}:/w", config.DOCKER_IMAGE, "bash", "-c",
        "rm -rf /w/build /w/java/build /w/cpp/build /w/python/build /w/python/pjrmi/extension*.so"])
    dirty = sh(["git", "status", "--short"], cwd=repo).stdout.strip()
    if dirty:
        print("WARNING PJRmi folder has changes\n" + dirty, flush=True)
    if shutil.disk_usage(config.ROOT).free < 8 * 10 ** 9:
        bad("Less than 8 GB of free disk space")
    try:
        names = [m.id for m in llm.client().models.list().data]
        if config.DEFAULT_MODEL not in names:
            bad(f"Model {config.DEFAULT_MODEL} is not in your key's model list")
        r = llm.chat(config.DEFAULT_MODEL,
                     [{"role": "system", "content": "You are a coding agent. Always use the tools."},
                      {"role": "user", "content": "Search the repo for the text LONG1."}], tools.TOOLS)
        if not (r.choices[0].message.tool_calls or []):
            bad("The model did not make a tool call in the probe")
    except openai.BadRequestError as e:
        bad("Tool call probe was rejected " + str(e)[:200])
    except Exception as e:
        bad("API check failed " + str(e)[:200])
    print("Check the tokens per day limit for your model on the Groq limits page. One run uses about 90000 tokens.")
    print("PREFLIGHT OK" if ok else "PREFLIGHT FAILED", flush=True)
    raise SystemExit(0 if ok else 1)


def main():
    p = argparse.ArgumentParser(prog="interop_bench.auto")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("preflight")
    s.add_argument("--repo", required=True)
    s.set_defaults(fn=cmd_preflight)
    s = sub.add_parser("mutate")
    s.add_argument("--repo", required=True)
    s.add_argument("--mutants", type=int, default=6)
    s.add_argument("--attempts", type=int, default=45)
    s.add_argument("--seed", type=int, default=7)
    s.set_defaults(fn=cmd_mutate)
    s = sub.add_parser("runall")
    s.add_argument("--repo", required=True)
    s.add_argument("--model", default=config.DEFAULT_MODEL)
    s.add_argument("--trials", type=int, default=1)
    s.add_argument("--max-steps", type=int, default=config.MAX_STEPS)
    s.set_defaults(fn=cmd_runall)
    s = sub.add_parser("pairs")
    s.set_defaults(fn=cmd_pairs)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
