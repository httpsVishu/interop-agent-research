"""One Sandbox = one git worktree at the base commit + one Docker container.

Why this design
- A worktree gives a clean copy of the repo per run without re-cloning.
- The worktree's .git file points to a host path that is not mounted in the
  container, so git does not work inside it. That stops the agent from
  reading the real fix out of history.
- The container has no network, so the agent cannot look the fix up online.
"""
import os
import shutil
import subprocess
import uuid
import shlex
from pathlib import Path

from . import config


def sh(cmd, cwd=None, inp=None, timeout=900):
    return subprocess.run(cmd, cwd=cwd, input=inp, capture_output=True,
                          text=True, timeout=timeout)


class Sandbox:
    def __init__(self, repo, task):
        self.repo = Path(repo).resolve()
        self.task = task
        self.path = (config.WORKTREES_DIR / f"{task.id}_{uuid.uuid4().hex[:6]}").resolve()
        self.cid = None
        self.base = task.base_commit

    def __enter__(self):
        config.WORKTREES_DIR.mkdir(exist_ok=True)
        r = sh(["git", "worktree", "add", "--detach", str(self.path),
                self.task.base_commit], cwd=self.repo)
        if r.returncode:
            raise RuntimeError("worktree failed " + r.stderr)
        if self.task.injection_patch:
            self._inject()
        
        cmd = ["docker", "run", "-d", "--rm", "--init",
               "--network", config.DOCKER_NETWORK,
               "-v", f"{self.path}:/repo",
               "-v", f"{config.GRADLE_VOLUME}:/root/.gradle",
               config.DOCKER_IMAGE, "sleep", "infinity"]
        r = sh(cmd)
        if r.returncode:
            self._remove_worktree()
            raise RuntimeError("docker run failed " + r.stderr)
        self.cid = r.stdout.strip()
        return self

    def __exit__(self, *exc):
        if self.cid:
            self._chown()
            sh(["docker", "kill", self.cid])
        self._remove_worktree()

    def _remove_worktree(self):
        sh(["git", "worktree", "remove", "--force", str(self.path)], cwd=self.repo)
        shutil.rmtree(self.path, ignore_errors=True)

    def _chown(self):
        """Files made by root inside the container become yours again."""
        sh(["docker", "exec", self.cid, "chown", "-R",
            f"{os.getuid()}:{os.getgid()}", "/repo"])

    # ---- actions the agent can take ----
    def exec(self, command, timeout=config.CMD_TIMEOUT):
        try:
            r = sh(["docker", "exec", "-w", "/repo", self.cid, "bash", "-lc", command],
                   timeout=timeout)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, "TIMEOUT"

    def _resolve(self, p):
        p = p.removeprefix("/repo/").lstrip("/")
        target = (self.path / p).resolve()
        return target if str(target).startswith(str(self.path)) else None

    def read_file(self, p, limit=20000):
        t = self._resolve(p)
        if not t or not t.is_file():
            return "no such file"
        return t.read_text(errors="replace")[:limit]

    def write_file(self, p, content):
        t = self._resolve(p)
        if not t:
            return "refused, path is outside the repo"
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_text(content)
        return "ok"

    def read_lines(self, p, start=1, end=200):
        """Show numbered lines. At most 200 per call so the agent pages through big files."""
        t = self._resolve(p)
        if not t or not t.is_file():
            return "no such file"
        lines = t.read_text(errors="replace").splitlines()
        try:
            start, end = max(1, int(start)), int(end)
        except (TypeError, ValueError):
            start, end = 1, 200
        end = min(len(lines), end, start + 79)
        body = "\n".join(f"{i}\t{lines[i - 1]}" for i in range(start, end + 1))
        return f"[{len(lines)} lines in file]\n{body}"

    def search(self, pattern, max_lines=60):
        """Case-insensitive code search that skips build output and binaries."""
        cmd = ("grep -rnI -i --exclude-dir=build --exclude-dir=.gradle --exclude-dir=lib "
               "--exclude-dir=__pycache__ --exclude='*.so' -e "
               + shlex.quote(pattern) + f" . | head -{max_lines}")
        _, out = self.exec(cmd)
        return out or "no matches"

    def replace_in_file(self, p, old, new):
        """Exact text replacement. Fails safely if the text is missing or not unique."""
        t = self._resolve(p)
        if not t or not t.is_file():
            return "no such file"
        text = t.read_text()
        n = text.count(old)
        if n == 0:
            return "old text not found, check whitespace"
        if n > 1:
            return f"old text appears {n} times, include more surrounding lines"
        t.write_text(text.replace(old, new))
        return "ok"

    # ---- actions the harness takes ----
    def apply_patch(self, patch):
        if not patch.strip():
            return True
        r = sh(["git", "apply", "--whitespace=nowarn", "-"], cwd=self.path, inp=patch)
        return r.returncode == 0

    def reset_test_files(self):
        """Throw away any edits to test files, then scoring applies the real tests."""
        base = self.base
        for f in self.task.test_files:
            existed = sh(["git", "cat-file", "-e", f"{base}:{f}"],
                         cwd=self.path).returncode == 0
            if existed:
                sh(["git", "checkout", base, "--", f], cwd=self.path)
            else:
                (self.path / f).unlink(missing_ok=True)

    def source_diff(self):
        """Returns (changed line count, changed files, diff text), ignoring tests and build output."""
        self._chown()
        sh(["git", "add", "-A"], cwd=self.path)
        base = self.base
        out = sh(["git", "diff", "--cached", "--numstat", base], cwd=self.path).stdout
        files, lines = [], 0
        for row in out.splitlines():
            added, deleted, name = row.split("\t", 2)
            is_artifact = any(p in "/" + name for p in config.ARTIFACT_PATTERNS)
            if added == "-" or name in self.task.test_files or is_artifact:
                continue
            files.append(name)
            lines += int(added) + int(deleted)
        diff = (sh(["git", "diff", "--cached", base, "--", *files],
                   cwd=self.path).stdout if files else "")
        return lines, files, diff

    def _inject(self):
        """Plant the bug and commit it, so later diffs measure only the agent's work."""
        if not self.apply_patch(self.task.injection_patch):
            self._remove_worktree()
            raise RuntimeError("injection patch did not apply")
        sh(["git", "add", "-A"], cwd=self.path)
        sh(["git", "-c", "user.name=bench", "-c", "user.email=bench@example.com",
            "commit", "-q", "-m", "injected bug"], cwd=self.path)
        self.base = sh(["git", "rev-parse", "HEAD"], cwd=self.path).stdout.strip()

    def revert_injection(self):
        """Undo the planted bug. Validation uses this as the perfect fix."""
        r = sh(["git", "apply", "-R", "--whitespace=nowarn", "-"],
               cwd=self.path, inp=self.task.injection_patch)
        return r.returncode == 0