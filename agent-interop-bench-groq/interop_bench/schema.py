"""A Task is one real bug fix from PJRmi's history, stored as one json file."""
import json
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class Task:
    id: str
    base_commit: str       # the repo state just before the fix
    fix_commit: str        # the real fix, used only to build the gold patch
    category: str          # python, java or cross (fix touches both languages)
    issue: str             # the bug report the agent sees. You rewrite this.
    test_files: list       # test files the fix added or changed
    test_patch: str        # hidden tests, applied only when scoring
    gold_patch: str        # the real fix, used only to validate the task
    test_cmd: str = "FILL_ME"   # command that runs only the relevant tests
    setup_cmd: str = ""         # optional build step before the tests
    run_hint: str = "FILL_ME"   # how the agent should build and test
    validated: bool = False     # set by the validate command
    notes: str = ""
    injection_patch: str = ""    # synthetic tasks only, the bug we plant
    origin: str = "mined"        # mined or synthetic

    @classmethod
    def load(cls, path):
        return cls(**json.loads(Path(path).read_text()))

    def save(self, path):
        Path(path).write_text(json.dumps(asdict(self), indent=2) + "\n")

    def is_ready(self):
        """False until you have filled in the FILL_ME fields by hand."""
        return "FILL_ME" not in (self.test_cmd + self.run_hint)