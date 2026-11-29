# Interop Agent Research

interop-agent-research is a small, reproducible benchmark that measures how well AI coding agents can find and fix bugs in software that spans two programming languages. It takes the open source project PJRmi, plants small bugs in its Java and Python code, gives an agent the failing tests inside a locked-down Docker sandbox and checks whether the agent's edit makes the original tests pass again. The main question is whether an agent copes as well when a bug sits on the other side of the Java and Python boundary from its failing test as it does when both are in the same language. It is an independent student project, and the first results are small and say more about the harness than about the models.

[PJRmi](https://github.com/deshaw/pjrmi) is an open source library from D. E. Shaw & Co. that connects Python and Java. Its package description calls it remote method invocation between the two languages. Python code can call Java methods and Java code can call back into Python, with support for passing numerical data such as NumPy arrays across the boundary. It is built from a Java library, a small C++ extension and a Python package, all assembled with Gradle, and it is released under the BSD 3-Clause license. This project uses PJRmi unmodified as a git submodule.

A bridge between two languages is a good place to test an agent. A fault in the Java code that reads data sent from Python can surface as a failing Python test, and the reverse. The agent has to follow the failure across the boundary to find its cause, which is harder than fixing a bug next to its failing test.

Status as of late November 2026. The harness works end to end. Two free models have been run on 7 planted-bug tasks. One fixed none and the other fixed one task, the same one in both of its two trials. The numbers are too small to say anything about cross-language difficulty.

This is not affiliated with D. E. Shaw, and the firm has not reviewed it. The bugs are planted, not real historical regressions.

### What this project does

- Plants one-line bugs, such as a flipped comparison or a changed constant, in four PJRmi source files.
- Keeps a planted bug only if an existing test catches it and the failure repeats on a rerun.
- Turns each kept bug into one or two tasks, one entered through the failing Python tests and one through the failing Java tests. A task is labelled `cross` when the bug and the failing test are in different languages.
- Runs the agent in a fresh worktree and a container with no network, then scores it by rerunning the original failing tests on its edit.

## How it works

1. **Bug planting.** The tool makes small edits to conditions in four PJRmi source files, such as flipping `>` to `>=`, swapping `and` with `or` or adding one to a constant.
2. **Filtering.** A planted bug becomes a task only if an existing test catches it and the failure repeats on a rerun. Clean-code tests that already fail are excluded.
3. **Tasks.** One bug can give up to two tasks. One uses the failing Python tests as the entry point and one uses the failing Java tests. A task is labelled `cross` when the bug and the failing test are in different languages and `java` or `python` when they match.
4. **Sandbox.** Each run gets a fresh git worktree at the base commit and a Docker container with no network. Git does not work inside the container, so the agent cannot read the real fix from history.
5. **Agent.** The agent sees the failing test names and command, and has five tools (`search`, `read_file`, `edit_file`, `bash`, `write_file`). It gets 30 steps. Old tool outputs are trimmed to keep requests small, which also makes the agent reread files.
6. **Scoring.** After the run, the original failing tests are run on the agent's version of the code. A task is fixed only if they pass.
7. **Resume.** Progress is saved after every agent step, so a run cut off by a quota limit resumes at the same step on the next launch.

## Results so far

Both models ran on free tiers with a 30 step limit. Qwen ran each task once and flash-lite ran each task twice.

| task | bug location | category | Qwen runs fixed | flash-lite runs fixed | faulty line shown to flash-lite |
|---|---|---|---|---|---|
| mut_03bf2be_javatest | PythonUnpickle.java:1045 | java | 0 of 1 | 0 of 2 | both runs |
| mut_0433135_javatest | PythonPickle.java:930 | java | 0 of 1 | 0 of 2 | neither |
| mut_53bbaa6_javatest | PythonPickle.java:403 | java | 0 of 1 | 2 of 2 | both runs |
| mut_0433135_pythontest | PythonPickle.java:930 | cross | 0 of 1 | 0 of 2 | neither |
| mut_db08ed6_javatest | __init__.py:4321 | cross | 0 of 1 | 0 of 2 | both runs |
| mut_ec6d0df_pythontest | PythonUnpickle.java:1506 | cross | 0 of 1 | 0 of 2 | neither |
| mut_eecf2db_pythontest | PythonUnpickle.java:586 | cross | 0 of 1 | 0 of 2 | both runs |

Counted by task, flash-lite fixed 1 of 7 tasks and Qwen fixed none. The fixed task was a java task. Flash-lite fixed it in both trials, in 16 and 11 steps, and edited only the faulty file each time. It fixed none of the 4 cross tasks and none of the other 2 java tasks.

Both flash-lite trials gave the same outcome on every task, so the second trial added almost no new information. The unit of evidence is the 7 tasks and not the 14 runs. At task level the java group is 1 of 3 fixed (95% interval 6% to 79%) and the cross group is 0 of 4 (0% to 49%). The intervals overlap almost completely, so these results do not show any difference between cross-language and single-language bugs.

The faulty line was shown to flash-lite on 4 of the 7 tasks and to Qwen on 3 of the 7. This counts `read_file` calls only, so views through shell commands are missed. On 3 of the 4 tasks where flash-lite was shown the line, it made no edit in either trial. A spot check of the last six steps of each unfixed flash-lite run in the first trial showed rereading of the same line ranges, which is likely a side effect of the trimmed context. The check is in `scripts/located.py`. It was not a full labelling of every transcript.

These numbers show that the harness can score a fix and that two small free models fix very little here. The Gemini model name is an alias that Google can repoint, so a rerun later may use a different model.

Raw rows are in `results/` and full transcripts are in `results/transcripts/`.

## Limitations

- Only 7 tasks and two small free models. Repeated trials of one model gave the same outcome, so they are not independent evidence.
- Bugs are planted by simple edits, not real historical fixes. Subtle flips such as `>` to `>=` may be unusually hard.
- No python-only tasks came out of the planting step.
- Giving the agent the failing test names makes tasks easier than a vague bug report.
- The 30 step cap and the trimmed context may be too tight. A zero can come from the model, the tasks or the loop, and these runs cannot separate them.
- The faulty line count only sees `read_file` calls.
- The test environment is memory constrained. Several tests fail on clean code in one long container run and are excluded from every task.
- Free tier providers may use prompts to improve their products. This is fine here because PJRmi is open source.

## Future scope

- Loosen the context trimming and compare the same tasks with and without it.
- Run a stronger model when quota allows.
- Add more trials per task for steadier numbers.
- Add more bugs, including python-only tasks, and bugs mined from real PJRmi history.
- Test how the step cap and the failing-test hint change the results.
- Label every failed transcript by hand with a failure reason.

## Layout

```
interop-agent-research/
  pjrmi/                      submodule, the code under test
  agent-interop-bench-groq/   the harness
    docker/Dockerfile         image with JDK 17, Python 3.12 and PJRmi's build needs
    interop_bench/
      config.py schema.py     settings and the task format
      sandbox.py scoring.py   worktree, container and the scoring rule
      llm.py agent.py tools.py  model client, agent loop and tools
      auto.py                 bug planting, batch runs and pair tables
      cli.py report.py        commands and result tables
    scripts/                  loop.sh, analyze.py, located.py and helpers
    tasks/                    one json file per task
    results/                  run rows, transcripts and analysis.md
```

## Reproduce

Needs Docker Desktop, Python 3.11 or newer and an API key for an OpenAI-compatible endpoint.

```
git clone --recurse-submodules <this repo>
cd interop-agent-research/agent-interop-bench-groq
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker build -t interop-bench docker/
cp .env.example .env        # add your key, base url and model
python -m interop_bench.auto preflight --repo ../pjrmi
python -m interop_bench.auto mutate --repo ../pjrmi --mutants 6
bash scripts/loop.sh        # resumable batch run, logs in logs/loop.log
python -m interop_bench.cli report
PYTHONPATH=. python scripts/analyze.py
PYTHONPATH=. python scripts/located.py
```

## Environment notes

PJRmi's Python code needs `psutil`, its C extension needs the `py3c` header and the container must run with `--init`, otherwise a forked child process stays behind and one test fails. All three are handled in the Dockerfile and the sandbox.

## License

MIT for the harness code. PJRmi keeps its own license.
