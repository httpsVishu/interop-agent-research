"""Counts, per model, the runs where a read_file call showed the line that holds the
planted bug. Shell views such as sed or cat are not counted, so it is a lower bound."""
import json
import re
from collections import defaultdict
from pathlib import Path

from interop_bench import config, report
from interop_bench.schema import Task

fault = {}
for p in config.TASKS_DIR.glob("mut_*.json"):
    t = Task.load(p)
    m = re.match(r"fault (\w+) (\S+):(\d+) ;", t.notes)
    if m:
        fault[t.id] = (m.group(2), int(m.group(3)))


def num(v, d):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


rows = defaultdict(list)
for r in report.load_rows():
    if r["task"] not in fault:
        continue
    rel, line = fault[r["task"]]
    d = json.load(open(config.ROOT / r["transcript"]))
    opened = viewed = False
    for e in d["transcript"]:
        if e.get("tool") != "read_file":
            continue
        a = e["args"]
        if Path(rel).name not in str(a.get("path") or a.get("file") or ""):
            continue
        opened = True
        s = num(a.get("start") or a.get("line_start") or a.get("start_line"), 1)
        en = num(a.get("end") or a.get("line_end") or a.get("end_line"), s + 79)
        if s <= line <= min(en, s + 79):
            viewed = True
    rows[r["model"]].append((r["task"], r["category"], r["resolved"], opened, viewed))

for m, items in rows.items():
    print("\n", m)
    for t, c, res, o, v in items:
        print("  ", t, c, "fixed" if res else "-", "file opened" if o else "-",
              "faulty line viewed" if v else "-")
    print("   faulty line viewed in", sum(1 for x in items if x[4]), "of", len(items),
          "runs, fixed", sum(1 for x in items if x[2]))
