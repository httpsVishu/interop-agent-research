"""Findings table. For each run it records whether the agent opened the faulty file
and what kind of outcome it had. Run after the job and the stability check."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from interop_bench import config, report
from interop_bench.schema import Task

tasks = {}
for p in sorted(config.TASKS_DIR.glob("mut_*.json")):
    t = Task.load(p)
    m = re.match(r"fault (\w+) (\S+):(\d+) ;", t.notes)
    if m:
        tasks[t.id] = (t, m.group(2), int(m.group(3)))

import os
MODEL = os.getenv("ANALYZE_MODEL", config.DEFAULT_MODEL)
all_rows = [r for r in report.load_rows() if r["task"] in tasks and r["model"] == MODEL]
rows = [r for r in all_rows if tasks[r["task"]][0].validated]
dropped = sorted({r["task"] for r in all_rows} - {r["task"] for r in rows})


def located(row, fault_rel):
    f = config.ROOT / row["transcript"]
    if not f.exists():
        return False
    base = Path(fault_rel).name
    for e in json.loads(f.read_text())["transcript"]:
        if e.get("tool") in ("read_file", "edit_file") and base in json.dumps(e.get("args", {})):
            return True
    return False


def outcome(row, fault_rel, loc):
    if row["resolved"]:
        return "fixed"
    if row["status"] == "tool_error":
        return "tool errors"
    if row["patch_lines"] == 0:
        return "found the file, made no edit" if loc else "never opened the faulty file"
    edited = [Path(x).name for x in row["files_changed"]]
    if Path(fault_rel).name in edited:
        return "edited the right file, wrong change"
    return "edited other files"


out = []
model = rows[0]["model"] if rows else "none"
out.append(f"## Findings for {model}")
out.append(f"{len(rows)} runs on {len({r['task'] for r in rows})} stable tasks. "
           f"Dropped as unstable {dropped or 'none'}")
out += ["", "| task | bug location | category | outcome | opened faulty file | steps | bad calls | files edited |",
        "|---|---|---|---|---|---|---|---|"]
by_cat, kinds = defaultdict(list), Counter()
for r in sorted(rows, key=lambda x: (x["category"], x["task"])):
    t, rel, line = tasks[r["task"]]
    loc = located(r, rel)
    res = outcome(r, rel, loc)
    kinds[(r["category"], res)] += 1
    by_cat[r["category"]].append((r, loc))
    out.append(f"| {r['task']} | {Path(rel).name}:{line} | {r['category']} | {res} | "
               f"{'yes' if loc else 'no'} | {r['steps']} | {r.get('bad_calls', 0)} | "
               f"{', '.join(Path(x).name for x in r['files_changed']) or '-'} |")

out += ["", "## By category", "",
        "| category | runs | fixed | 95% CI | opened faulty file |", "|---|---|---|---|---|"]
for cat, items in sorted(by_cat.items()):
    n = len(items)
    k = sum(1 for r, _ in items if r["resolved"])
    lo, hi = report.wilson(k, n)
    out.append(f"| {cat} | {n} | {k} | {lo:.0%} to {hi:.0%} | {sum(1 for _, l in items if l)} of {n} |")

out += ["", "## Outcome counts", ""]
for (cat, res), n in sorted(kinds.items()):
    out.append(f"- {cat} {res} {n}")
text = "\n".join(out)
(config.RESULTS_DIR / "analysis.md").write_text(text + "\n")
print(text)
