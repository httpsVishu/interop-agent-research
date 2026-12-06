"""Side by side comparison on trial 0 only, so every model is counted the same way."""
import re
from collections import defaultdict

from interop_bench import config, report
from interop_bench.schema import Task

rows = [r for r in report.load_rows() if r["task"].startswith("mut_") and r["trial"] == 0]
if not rows:
    raise SystemExit("No results yet.")
models = sorted({r["model"] for r in rows})
by = defaultdict(dict)
for r in rows:
    by[r["task"]][r["model"]] = r
cat, note = {}, {}
for p in config.TASKS_DIR.glob("mut_*.json"):
    t = Task.load(p)
    cat[t.id] = t.category
    m = re.match(r"fault (\w+) (\S+):(\d+) ;", t.notes)
    note[t.id] = f"{m.group(2).split('/')[-1]}:{m.group(3)}" if m else ""

print("## Per task, trial 0 only\n")
print("| task | bug location | category | " + " | ".join(models) + " |")
print("|---|---|---|" + "---|" * len(models))
for tid in sorted(by, key=lambda x: (cat.get(x, ""), x)):
    cells = ["-" if by[tid].get(m) is None else ("fixed" if by[tid][m]["resolved"] else "no") for m in models]
    print(f"| {tid} | {note.get(tid, '')} | {cat.get(tid, '')} | " + " | ".join(cells) + " |")


def summarize(title, per_model):
    print(f"\n## {title}\n")
    print("| model | category | tasks | fixed | 95% CI |")
    print("|---|---|---|---|---|")
    for m in models:
        for c in ("cross", "java", "python", "all"):
            ts = [t for t in per_model[m] if c == "all" or cat.get(t) == c]
            if not ts:
                continue
            k = sum(1 for t in ts if by[t][m]["resolved"])
            lo, hi = report.wilson(k, len(ts))
            print(f"| {m} | {c} | {len(ts)} | {k} | {lo:.0%} to {hi:.0%} |")


common = [t for t in by if all(m in by[t] for m in models)]
summarize(f"On the {len(common)} tasks every model ran", {m: common for m in models})
summarize("On all tasks each model ran", {m: [t for t in by if m in by[t]] for m in models})
