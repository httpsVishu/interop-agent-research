"""The agent loop. Bad tool calls are retried without costing a step. Exact repeats of a
call get a warning. Progress is saved after every step, so a run cut off by a quota wall
resumes at the same step on the next launch."""
import json

import openai

from . import config, llm, tools

MAX_BAD_IN_ROW = 6

SYSTEM = """You are a software engineer fixing a bug in the repository mounted at /repo.
Rules
- You have no network access and no git history. Work only with the files in /repo.
- First run the failing test command you were given, to see the failure.
- Use the search tool with distinctive words from the failure or the bug report. Search is not case sensitive and can be limited to a folder with path.
- Open about 60 lines around the best match with read_file. If a search gives nothing useful, change the words. Never repeat a call.
- Change code with edit_file. Use write_file only to create small new files.
- Builds take a few minutes. Rebuild once after each edit and run only the failing test.
- Make the smallest correct change. Never edit test files.
- When the failing test passes, reply with a short summary and make no tool call."""


def _size(messages):
    return sum(len(json.dumps(m)) for m in messages)


def _trim(messages, keep=3):
    """Stub out old tool outputs. Keep fewer if the context is still too big."""
    idx = [i for i, m in enumerate(messages) if m.get("role") == "tool"]
    for k in (keep, 1):
        for i in idx[:max(0, len(idx) - k)]:
            messages[i]["content"] = "[old output trimmed]"
        if _size(messages) < config.MAX_CONTEXT_CHARS:
            break


def _short(args):
    return {k: (v[:300] + "..." if isinstance(v, str) and len(v) > 300 else v)
            for k, v in args.items()}


def _save(path, state):
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(path)


def run_agent(sb, model, max_steps, ckpt=None):
    prompt = (f"Bug report\n{sb.task.issue}\n\n"
              f"Failing test command\n{sb.task.test_cmd}\n\n"
              f"How to build and test\n{sb.task.run_hint}")
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt}]
    transcript, tin, tout = [], 0, 0
    steps, bad, bad_row, stop = 0, 0, 0, "step_limit"
    seen, diff = {}, ""

    if ckpt is not None and ckpt.exists():
        st = json.loads(ckpt.read_text())
        messages, transcript = st["messages"], st["transcript"]
        steps, bad, tin, tout = st["steps"], st["bad"], st["tin"], st["tout"]
        seen, diff = st["seen"], st.get("diff", "")
        if diff:
            sb.apply_patch(diff)
        print("resuming from step", steps, flush=True)

    while steps < max_steps:
        try:
            resp = llm.chat(model, messages, tools.TOOLS)
        except openai.BadRequestError as e:
            bad += 1
            bad_row += 1
            transcript.append({"step": steps + 1, "model_text": "BAD TOOL CALL " + str(e)[:200]})
            if bad_row >= MAX_BAD_IN_ROW:
                stop = "tool_errors"
                break
            continue
        bad_row = 0
        steps += 1
        if resp.usage:
            tin += resp.usage.prompt_tokens or 0
            tout += resp.usage.completion_tokens or 0
        if not resp.choices:
            stop = "blocked"
            break
        msg = resp.choices[0].message
        entry = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            entry["tool_calls"] = [
                {"id": c.id, "type": "function",
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in msg.tool_calls]
        messages.append(entry)
        if msg.content:
            transcript.append({"step": steps, "model_text": msg.content[:2000]})
        if not msg.tool_calls:
            stop = "done"
            break
        changed = False
        for c in msg.tool_calls:
            try:
                args = json.loads(c.function.arguments or "{}")
                if not isinstance(args, dict):
                    args = {}
            except json.JSONDecodeError:
                args = {}
            sig = c.function.name + json.dumps(args, sort_keys=True)
            seen[sig] = seen.get(sig, 0) + 1
            if seen[sig] >= 3:
                out = "You already made this exact call 3 times with the same result. Do something different."
            else:
                out = tools.run(sb, c.function.name, args)
            if c.function.name not in ("search", "read_file"):
                changed = True
            transcript.append({"step": steps, "tool": c.function.name,
                               "args": _short(args), "output": out[:1500]})
            messages.append({"role": "tool", "tool_call_id": c.id, "content": out})
        _trim(messages)
        if changed:
            diff = sb.source_diff()[2]
        _save(ckpt, {"messages": messages, "transcript": transcript, "steps": steps,
                     "bad": bad, "tin": tin, "tout": tout, "seen": seen, "diff": diff})

    return {"steps": steps, "bad_calls": bad, "stop_reason": stop,
            "tokens_in": tin, "tokens_out": tout, "transcript": transcript}
