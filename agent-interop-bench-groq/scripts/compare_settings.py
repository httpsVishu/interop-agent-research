"""Flash-lite under each agent setting. A setting is the step limit plus how many
old tool outputs the agent keeps. Minutes cover the whole run, including builds."""
import re

from interop_bench import config, report
from interop_bench.schema import Task

MODEL = "gemini-flash-lite-latest"
rows = [r for r in report.load_rows() if r["model"] == MODEL and r["task"].startswith("mut_")]
if not rows:
    raise SystemExit("No results yet.")


def cond(r):
    return (r.get("max_steps", 30), r.get("keep_outputs", 3))


first = {}
for r in sorted(rows, key=lambda x: x["trial"]):
    first.setdefault((r["task"], cond(r)), r)   # one run per task and setting
conds = sorted({c for _, c in first})
cat, note = {}, {}
for p in config.TASKS_DIR.glob("mut_*.json"):
    t = Task.load(p)
    cat[t.id] = t.category
    m = re.match(r"fault (\w+) (\S+):(\d+) ;", t.notes)
    note[t.id] = f"{m.group(2).split('/')[-1]}:{m.group(3)}" if m else ""


def label(c):
    return f"{c[0]} steps, keep {c[1]}"


def cell(r):
    if r is None:
        return "-"
    return ("fixed in " if r["resolved"] else "no fix, ") + f"{r['steps']} steps, {r['secs'] / 60:.0f} min"


tasks = sorted({t for t, _ in first}, key=lambda x: (cat.get(x, ""), x))
print("## Per task\n")
print("| task | bug location | category | " + " | ".join(label(c) for c in conds) + " |")
print("|---|---|---|" + "---|" * len(conds))
for t in tasks:
    print(f"| {t} | {note.get(t, '')} | {cat.get(t, '')} | "
          + " | ".join(cell(first.get((t, c))) for c in conds) + " |")

print("\n## By setting\n")
print("| setting | category | tasks | fixed | 95% CI | avg minutes | avg steps | avg tokens |")
print("|---|---|---|---|---|---|---|---|")
for c in conds:
    for g in ("cross", "java", "python", "all"):
        rs = [first[(t, c)] for t in tasks if (t, c) in first and (g == "all" or cat.get(t) == g)]
        if not rs:
            continue
        n = len(rs)
        k = sum(1 for r in rs if r["resolved"])
        lo, hi = report.wilson(k, n)
        print(f"| {label(c)} | {g} | {n} | {k} | {lo:.0%} to {hi:.0%} | "
              f"{sum(r['secs'] for r in rs) / n / 60:.0f} | {sum(r['steps'] for r in rs) / n:.1f} | "
              f"{sum(r['tokens_in'] + r['tokens_out'] for r in rs) / n:,.0f} |")
