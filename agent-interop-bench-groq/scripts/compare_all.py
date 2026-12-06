"""Read only comparison. Prints tables and numbers, writes nothing.
A setting is the step limit plus how many old tool outputs the agent keeps in view.
Counts are by task and use the first run of each task under each setting."""
import math
import re
from collections import Counter, defaultdict

from interop_bench import config, report
from interop_bench.schema import Task


def fisher(a, b, c, d):
    """Two sided Fisher exact p for [[a, b], [c, d]]. Rows are the two groups, columns fixed and not fixed."""
    n = a + b + c + d
    r1, c1 = a + b, a + c
    if n == 0:
        return None

    def prob(x):
        return math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1)

    obs = prob(a)
    lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    return sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= obs * (1 + 1e-9))


def avg(xs):
    return sum(xs) / len(xs) if xs else 0.0


def cond(r):
    return (r.get("max_steps", 30), r.get("keep_outputs", 3))


def label(c):
    return f"{c[0]} steps, keep {c[1]}"


tasks = {}
for p in sorted(config.TASKS_DIR.glob("mut_*.json")):
    t = Task.load(p)
    m = re.match(r"fault (\w+) (\S+):(\d+) ;", t.notes)
    tasks[t.id] = {"cat": t.category, "valid": t.validated,
                   "where": (m.group(2).split("/")[-1] + ":" + m.group(3)) if m else ""}
rows = [r for r in report.load_rows() if r["task"] in tasks]
if not rows:
    raise SystemExit("No results yet.")
models = sorted({r["model"] for r in rows})

runs = defaultdict(dict)
seen = set()
for r in sorted(rows, key=lambda x: x["trial"]):
    key = (r["model"], cond(r), r["task"])
    if key not in seen:
        seen.add(key)
        runs[(r["model"], cond(r))][r["task"]] = r
combos = sorted(runs, key=lambda mc: (mc[0], mc[1]))


def in_group(t, g):
    cat = tasks[t]["cat"]
    return g == "all" or (g == "same" and cat != "cross") or cat == g


def pick(m, c, g="all"):
    return [r for t, r in runs.get((m, c), {}).items() if in_group(t, g)]


def counts(rs):
    return sum(1 for r in rs if r["resolved"]), len(rs)


def tok(r):
    return r["tokens_in"] + r["tokens_out"]


order = sorted(tasks, key=lambda x: (tasks[x]["cat"], x))

# 1
print("## 1 Inventory\n")
print("| model | setting | rows | tasks | trials seen | statuses |")
print("|---|---|---|---|---|---|")
for m, c in combos:
    rs = [r for r in rows if r["model"] == m and cond(r) == c]
    st = dict(Counter(r["status"] for r in rs))
    print(f"| {m} | {label(c)} | {len(rs)} | {len({r['task'] for r in rs})} | "
          f"{sorted({r['trial'] for r in rs})} | {st} |")
cats = Counter(v["cat"] for v in tasks.values())
print(f"\nTasks on disk {len(tasks)} from {len({t.split('_')[1] for t in tasks})} bugs, by category {dict(cats)}")
print("Tasks not validated", [t for t, v in tasks.items() if not v["valid"]] or "none")

# 2
print("\n## 2 Per task, first run per setting\n")
print("| task | bug location | category | " + " | ".join(f"{m}, {label(c)}" for m, c in combos) + " |")
print("|---|---|---|" + "---|" * len(combos))


def cell(m, c, t):
    r = runs.get((m, c), {}).get(t)
    if not r:
        return "-"
    return ("fixed" if r["resolved"] else "no") + f" ({r['steps']} steps, {r['secs'] / 60:.0f} min)"


for t in order:
    print(f"| {t} | {tasks[t]['where']} | {tasks[t]['cat']} | " + " | ".join(cell(m, c, t) for m, c in combos) + " |")

# 3
print("\n## 3 By setting and category\n")
print("| model | setting | category | tasks | fixed | 95% interval | avg minutes | avg steps | avg tokens |")
print("|---|---|---|---|---|---|---|---|---|")
for m, c in combos:
    for g in ("cross", "java", "python", "same", "all"):
        rs = pick(m, c, g)
        if not rs:
            continue
        k, n = counts(rs)
        lo, hi = report.wilson(k, n)
        print(f"| {m} | {label(c)} | {g} | {n} | {k} | {lo:.0%} to {hi:.0%} | "
              f"{avg([r['secs'] for r in rs]) / 60:.0f} | {avg([r['steps'] for r in rs]):.1f} | "
              f"{avg([tok(r) for r in rs]):,.0f} |")

# 4
print("\n## 4 Same model, lowest setting against highest setting\n")
shown = False
for m in models:
    cs = sorted({c for (mm, c) in runs if mm == m})
    if len(cs) < 2:
        continue
    shown = True
    c1, c2 = cs[0], cs[-1]
    a, b = runs[(m, c1)], runs[(m, c2)]
    both = sorted(set(a) & set(b))
    k1 = sum(1 for t in both if a[t]["resolved"])
    k2 = sum(1 for t in both if b[t]["resolved"])
    gained = [t for t in both if b[t]["resolved"] and not a[t]["resolved"]]
    lost = [t for t in both if a[t]["resolved"] and not b[t]["resolved"]]
    print(f"{m}, {label(c1)} against {label(c2)}")
    print(f"- Tasks run under both settings {len(both)}")
    print(f"- Fixed under {label(c1)} {k1} of {len(both)}, under {label(c2)} {k2} of {len(both)}")
    print(f"- Gained {gained or 'none'}")
    print(f"- Lost {lost or 'none'}")
    only2 = sorted(set(b) - set(a))
    if only2:
        k = sum(1 for t in only2 if b[t]["resolved"])
        print(f"- Tasks that ran only under {label(c2)} {len(only2)}, fixed {k}")
    print()
if not shown:
    print("No model has more than one setting.")

# 5
print("## 5 Cross against same language\n")
print("| model | setting | cross fixed | cross interval | same fixed | same interval | Fisher p |")
print("|---|---|---|---|---|---|---|")
for m, c in combos:
    cr, sm = pick(m, c, "cross"), pick(m, c, "same")
    if not cr or not sm:
        continue
    kc, nc = counts(cr)
    ks, ns = counts(sm)
    p = fisher(ks, ns - ks, kc, nc - kc)
    lc, hc = report.wilson(kc, nc)
    ls, hs = report.wilson(ks, ns)
    print(f"| {m} | {label(c)} | {kc} of {nc} | {lc:.0%} to {hc:.0%} | {ks} of {ns} | {ls:.0%} to {hs:.0%} | {p:.3f} |")

# 6
print("\n## 6 Same bug entered through a Python test and a Java test\n")
for m, c in combos:
    bugs = defaultdict(dict)
    for t, r in runs[(m, c)].items():
        parts = t.split("_")
        bugs[parts[1]][parts[2]] = r["resolved"]
    pairs = {b: v for b, v in bugs.items() if "pythontest" in v and "javatest" in v}
    if not pairs:
        continue
    print(f"{m}, {label(c)}")
    print("| bug | python test entry | java test entry |")
    print("|---|---|---|")
    for b, v in sorted(pairs.items()):
        print(f"| {b} | {'fixed' if v['pythontest'] else 'no'} | {'fixed' if v['javatest'] else 'no'} |")
    both = sum(1 for v in pairs.values() if v["pythontest"] and v["javatest"])
    neither = sum(1 for v in pairs.values() if not v["pythontest"] and not v["javatest"])
    only_py = sum(1 for v in pairs.values() if v["pythontest"] and not v["javatest"])
    only_jv = sum(1 for v in pairs.values() if v["javatest"] and not v["pythontest"])
    print(f"Pairs {len(pairs)}, both fixed {both}, neither {neither}, only python entry {only_py}, only java entry {only_jv}\n")

# 7
print("## 7 Effort\n")
print("| model | setting | group | runs | avg minutes | avg steps | avg tokens | avg bad calls |")
print("|---|---|---|---|---|---|---|---|")
for m, c in combos:
    rs = pick(m, c)
    groups = [("fixed", [r for r in rs if r["resolved"]]), ("not fixed", [r for r in rs if not r["resolved"]]),
              ("cross", pick(m, c, "cross")), ("same language", pick(m, c, "same"))]
    for name, xs in groups:
        if not xs:
            continue
        print(f"| {m} | {label(c)} | {name} | {len(xs)} | {avg([r['secs'] for r in xs]) / 60:.0f} | "
              f"{avg([r['steps'] for r in xs]):.1f} | {avg([tok(r) for r in xs]):,.0f} | "
              f"{avg([r.get('bad_calls', 0) for r in xs]):.1f} |")
print("\nMinutes cover the whole run including the sandbox and scoring builds.")

# 8
print("\n## 8 Every run in order\n")
for m in models:
    print(m)
    for t in order:
        rr = sorted([r for r in rows if r["model"] == m and r["task"] == t], key=lambda x: x["trial"])
        if not rr:
            continue
        s = ", ".join(f"t{r['trial']} {'fixed' if r['resolved'] else r['status']} {r['steps']} of {cond(r)[0]} steps"
                      for r in rr)
        print(f"- {t} {tasks[t]['cat']} {tasks[t]['where']} {s}")
    print()
