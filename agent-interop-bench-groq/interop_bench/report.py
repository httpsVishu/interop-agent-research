"""Turns raw run rows into tables. Uses Wilson intervals because samples are small."""
import collections
import json
import math

from . import config
from .schema import Task


def wilson(k, n, z=1.96):
    """95 percent confidence interval for a pass rate. Honest even at n=10."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d, (c + m) / d


def avg(xs):
    return sum(xs) / len(xs) if xs else 0.0


def load_rows():
    rows = []
    for f in sorted(config.RESULTS_DIR.glob("*.jsonl")):
        rows += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    return rows


def gold_sizes():
    return {t.id: len((t.gold_patch or t.injection_patch).splitlines())
            for t in (Task.load(p) for p in config.TASKS_DIR.glob("*.json"))}


def build():
    rows, gold = load_rows(), gold_sizes()
    if not rows:
        return "No results yet."
    out = ["## Results by category", "",
           "| model | category | runs | resolved | 95% CI | no_patch | step_limit | "
           "tool_error | avg bad calls | avg steps | avg patch lines | avg gold lines | avg tokens |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    groups = collections.defaultdict(list)
    for r in rows:
        label = f"{r.get('origin', 'mined')}/{r['category']}"
        groups[(r["model"], label)].append(r)
        groups[(r["model"], "all")].append(r)
    for (model, cat), rs in sorted(groups.items()):
        n = len(rs)
        k = sum(r["resolved"] for r in rs)
        lo, hi = wilson(k, n)
        out.append(
            f"| {model} | {cat} | {n} | {k / n:.0%} | {lo:.0%} to {hi:.0%} | "
            f"{sum(r['status'] == 'no_patch' for r in rs)} | "
            f"{sum(r['status'] == 'step_limit' for r in rs)} | "
            f"{sum(r['status'] == 'tool_error' for r in rs)} | "
            f"{avg([r.get('bad_calls', 0) for r in rs]):.1f} | "
            f"{avg([r['steps'] for r in rs]):.1f} | "
            f"{avg([r['patch_lines'] for r in rs]):.1f} | "
            f"{avg([gold.get(r['task'], 0) for r in rs]):.1f} | "
            f"{avg([r['tokens_in'] + r['tokens_out'] for r in rs]):,.0f} |")

    out += ["", "## Per task", "",
            "| task | category | model | passes | statuses |", "|---|---|---|---|---|"]
    by_task = collections.defaultdict(list)
    for r in rows:
        by_task[(r["task"], r["category"], r["model"])].append(r)
    for (task, cat, model), rs in sorted(by_task.items()):
        out.append(f"| {task} | {cat} | {model} | "
                   f"{sum(r['resolved'] for r in rs)}/{len(rs)} | "
                   f"{', '.join(r['status'] for r in rs)} |")

    out += ["", "## Failed runs to read by hand", ""]
    for r in rows:
        if not r["resolved"]:
            out.append(f"- {r['task']} trial {r['trial']} ({r['status']}) {r['transcript']}")
    return "\n".join(out)


def main():
    text = build()
    (config.RESULTS_DIR / "summary.md").write_text(text + "\n")
    print(text)