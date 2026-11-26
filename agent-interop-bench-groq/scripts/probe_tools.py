"""Counts how many of 9 requests a model answers with a valid tool call."""
import json
import sys

from interop_bench import llm
from interop_bench.tools import TOOLS

PROMPTS = [
    "Search the repo for the text LONG1.",
    "Show lines 1030 to 1040 of java/src/main/java/com/deshaw/python/PythonUnpickle.java.",
    "In the file demo.py replace the text 'a > 8' with 'a > 9'.",
]


def probe(model, n=9):
    ok = 0
    for i in range(n):
        messages = [{"role": "system", "content": "You are a coding agent. Always use the tools."},
                    {"role": "user", "content": PROMPTS[i % 3]}]
        try:
            r = llm.chat(model, messages, TOOLS)
            calls = r.choices[0].message.tool_calls or []
            for c in calls:
                json.loads(c.function.arguments or "{}")
            ok += 1 if calls else 0
        except Exception as e:
            print("  failed", str(e)[:100].replace("\n", " "))
    print(model, f"{ok}/{n} valid tool calls")


for m in sys.argv[1:]:
    probe(m)
