"""All agent tools. Forgiving about argument names, strict about results.
Models often use their own names (line_start for start), so we accept common
aliases and give a clear error for anything else, so the model can self-correct."""
import shlex

VALID = {
    "search": ("pattern", "path"),
    "read_file": ("path", "start", "end"),
    "edit_file": ("path", "old", "new"),
    "bash": ("command",),
    "write_file": ("path", "content"),
}

ALIASES = {
    "pattern": ("pattern", "query", "text", "regex", "keyword", "term"),
    "path": ("path", "file", "filename", "file_path", "dir", "directory"),
    "start": ("start", "line_start", "start_line", "from_line", "begin", "offset"),
    "end": ("end", "line_end", "end_line", "to_line"),
    "old": ("old", "old_str", "old_text", "find"),
    "new": ("new", "new_str", "new_text", "replace", "replacement"),
    "command": ("command", "cmd"),
    "content": ("content", "contents", "text"),
}

REQUIRED = {
    "search": ("pattern",), "read_file": ("path",), "edit_file": ("path", "old", "new"),
    "bash": ("command",), "write_file": ("path", "content"),
}


def _fn(name, desc, props):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props}}}


TOOLS = [
    _fn("search", "Case-insensitive search of source files (java, py, cpp, h, gradle). "
        "Returns file, line number and the matching line. Optional path limits the search to a folder.",
        {"pattern": {"type": "string"}, "path": {"type": "string"}}),
    _fn("read_file", "Read numbered lines of a file. Shows at most 80 lines per call, "
        "so pass start and end to move around.",
        {"path": {"type": "string"}, "start": {"type": "integer"}, "end": {"type": "integer"}}),
    _fn("edit_file", "Replace one exact piece of text in a file. The old text must appear exactly once.",
        {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}),
    _fn("bash", "Run a shell command inside /repo.", {"command": {"type": "string"}}),
    _fn("write_file", "Write a whole new file.",
        {"path": {"type": "string"}, "content": {"type": "string"}}),
]


def normalize(tool, args):
    out, used = {}, set()
    for canon in VALID[tool]:
        for key in ALIASES[canon]:
            if key in args:
                out[canon] = args[key]
                used.add(key)
                break
    return out, [k for k in args if k not in used]


def _search(sb, pattern, path):
    path = (path or ".").strip()
    if path in ("/repo", "/repo/"):
        path = "."
    target = sb._resolve(path)
    if target is None or not target.exists():
        return "no such path"
    rel = "." if target == sb.path else str(target.relative_to(sb.path))
    cmd = ("grep -rnI -i --exclude-dir=build --exclude-dir=.gradle --exclude-dir=lib "
           "--exclude-dir=__pycache__ --include='*.java' --include='*.py' --include='*.cpp' "
           "--include='*.h' --include='*.gradle' -e " + shlex.quote(str(pattern)) + " " + shlex.quote(rel))
    _, out = sb.exec(cmd)
    lines = out.splitlines()
    if not lines:
        return "no matches"
    body = "\n".join(l[:200] for l in lines[:40])
    if len(lines) > 40:
        body += f"\n[{len(lines) - 40} more matches hidden, narrow the pattern or path]"
    return body


def _read(sb, path, start=1, end=None):
    t = sb._resolve(path or "")
    if not t or not t.is_file():
        return "no such file"
    lines = t.read_text(errors="replace").splitlines()
    try:
        start = max(1, int(start))
    except (TypeError, ValueError):
        start = 1
    try:
        end = int(end) if end is not None else start + 79
    except (TypeError, ValueError):
        end = start + 79
    if start > len(lines):
        return f"file has only {len(lines)} lines"
    end = min(len(lines), end, start + 79)
    body = "\n".join(f"{i}\t{lines[i - 1][:220]}" for i in range(start, end + 1))
    return f"[lines {start}-{end} of {len(lines)}]\n{body}"


def _edit(sb, path, old, new):
    t = sb._resolve(path or "")
    if not t or not t.is_file():
        return "no such file"
    text = t.read_text()
    n = text.count(old)
    if n == 0:
        return "old text not found, check the exact text and whitespace"
    if n > 1:
        return f"old text appears {n} times, include more surrounding lines"
    t.write_text(text.replace(old, new))
    return "ok"


def run(sb, name, raw_args):
    if name not in VALID:
        return "unknown tool " + str(name) + ". Tools are " + ", ".join(VALID)
    a, unknown = normalize(name, raw_args)
    if unknown:
        return f"error, unknown argument(s) {unknown}. {name} takes {list(VALID[name])}"
    for req in REQUIRED[name]:
        if req not in a:
            return f"error, missing argument {req}"
    if name == "search":
        return _search(sb, a["pattern"], a.get("path"))
    if name == "read_file":
        return _read(sb, a["path"], a.get("start", 1), a.get("end"))
    if name == "edit_file":
        return _edit(sb, a["path"], a["old"], a["new"])
    if name == "write_file":
        return sb.write_file(a["path"], a["content"])
    code, out = sb.exec(a["command"])
    return f"[exit {code}]\n{out[-1500:]}"
