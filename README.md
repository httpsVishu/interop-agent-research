<<<<<<< HEAD
# Interop Agent Research

A small benchmark harness that tests how well LLM coding agents fix bugs in [PJRmi](https://github.com/deshaw/pjrmi), an open source bridge between Python and Java.

This is an independent student project. It is not affiliated with D. E. Shaw. PJRmi is included as a git submodule and is used unmodified.

Status as of November 2026. The harness works end to end. The first model result is a null result, and a second model run is planned.

## Research question

When a bug sits in Java code but the failing test is a Python test (or the other way round), can an AI coding agent still trace the failure across the language boundary and fix it?

## How it works

1. **Bug planting.** The tool makes small edits to conditions in four PJRmi source files, such as flipping `>` to `>=`, swapping `and` with `or` or adding one to a constant.
2. **Filtering.** A planted bug becomes a task only if an existing test catches it and the failure repeats on a rerun. Clean-code tests that already fail are excluded.
3. **Tasks.** One bug can give up to two tasks. One uses the failing Python tests as the entry point and one uses the failing Java tests. A task is labelled `cross` when the bug and the failing test are in different languages and `java` or `python` when they match.
4. **Sandbox.** Each run gets a fresh git worktree at the base commit and a Docker container with no network. Git does not work inside the container, so the agent cannot read the real fix from history.
5. **Agent.** The agent sees the failing test names and command, and has five tools (`search`, `read_file`, `edit_file`, `bash`, `write_file`). It gets 30 steps. Old tool outputs are trimmed to keep requests small.
6. **Scoring.** After the run, the original failing tests are run on the agent's version of the code. A task is fixed only if they pass.
7. **Resume.** Progress is saved after every agent step, so a run cut off by a quota limit resumes at the same step on the next launch.

## Results so far

Model is Qwen3.8-27B through the Groq free tier. One trial per task, 30 steps.

| category | runs | fixed | 95% interval | opened the faulty file |
|---|---|---|---|---|
| cross | 4 | 0 | 0% to 49% | 2 of 4 |
| java | 3 | 0 | 0% to 56% | 2 of 3 |

All 7 runs hit the step limit and none made a single edit. In 4 of 7 runs the agent opened the file that held the planted bug, and in 3 of those it still made no edit. Tool calls were reliable, with an average of 0.4 invalid calls per run.

What this shows is that the pipeline works and that a free 27B model sets a floor of zero on this task set. It does not show anything about whether cross-language bugs are harder. With zero fixes in both groups there is nothing to compare.

Raw rows are in `results/` and full transcripts are in `results/transcripts/`.

## Limitations

- Only 7 tasks, one trial each, and one weak model.
- Bugs are planted by simple edits, not real historical fixes. Subtle flips such as `>` to `>=` may be unusually hard.
- No python-only tasks came out of the planting step.
- Giving the agent the failing test names makes tasks easier than a vague bug report.
- The 30 step cap and the trimmed context may be too tight. A zero can come from the model, the tasks or the loop, and this run cannot separate them.
- The `opened the faulty file` label only checks that the file name appeared in a tool call. It does not prove the agent read the faulty lines.
- The test environment is memory constrained. Several tests fail on clean code in one long container run and are excluded from every task.
- Free tier providers may use prompts to improve their products. This is fine here because PJRmi is open source.

## Future scope

- Run the same tasks with a Gemini model on the free tier, using the resume feature to spread the runs over several days, and report both models side by side.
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
    scripts/                  loop.sh, analyze.py, show.py and helpers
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
```

## Environment notes

PJRmi's Python code needs `psutil`, its C extension needs the `py3c` header and the container must run with `--init`, otherwise a forked child process stays behind and one test fails. All three are handled in the Dockerfile and the sandbox.

## License

MIT for the harness code. PJRmi keeps its own license.
=======
# interop-agent-research

A small benchmark harness that tests how well LLM coding agents fix bugs in [PJRmi](https://github.com/deshaw/pjrmi), an open source bridge between Python and Java.

This is an independent student project. It is not affiliated with D. E. Shaw. PJRmi is included as a git submodule and is used unmodified.

Status as of November 2026. The harness works end to end. Two free models have been run. One fixed none of the 7 tasks and the other fixed one.

## Research question

When a bug sits in Java code but the failing test is a Python test (or the other way round), can an AI coding agent still trace the failure across the language boundary and fix it?

## How it works

1. **Bug planting.** The tool makes small edits to conditions in four PJRmi source files, such as flipping `>` to `>=`, swapping `and` with `or` or adding one to a constant.
2. **Filtering.** A planted bug becomes a task only if an existing test catches it and the failure repeats on a rerun. Clean-code tests that already fail are excluded.
3. **Tasks.** One bug can give up to two tasks. One uses the failing Python tests as the entry point and one uses the failing Java tests. A task is labelled `cross` when the bug and the failing test are in different languages and `java` or `python` when they match.
4. **Sandbox.** Each run gets a fresh git worktree at the base commit and a Docker container with no network. Git does not work inside the container, so the agent cannot read the real fix from history.
5. **Agent.** The agent sees the failing test names and command, and has five tools (`search`, `read_file`, `edit_file`, `bash`, `write_file`). It gets 30 steps. Old tool outputs are trimmed to keep requests small.
6. **Scoring.** After the run, the original failing tests are run on the agent's version of the code. A task is fixed only if they pass.
7. **Resume.** Progress is saved after every agent step, so a run cut off by a quota limit resumes at the same step on the next launch.

## Results so far

Both models ran on free tiers with one trial per task and a 30 step limit.

| model | category | runs | fixed | 95% interval | opened the faulty file |
|---|---|---|---|---|---|
| Qwen3.8-27B (Groq) | cross | 4 | 0 | 0% to 49% | 2 of 4 |
| Qwen3.8-27B (Groq) | java | 3 | 0 | 0% to 56% | 2 of 3 |
| Gemini flash-lite (alias gemini-flash-lite-latest) | cross | 4 | 0 | 0% to 49% | 3 of 4 |
| Gemini flash-lite (alias gemini-flash-lite-latest) | java | 3 | 1 | 6% to 79% | 3 of 3 |

Qwen fixed none of the 7 tasks and flash-lite fixed one. The one fix was a java task, done in 16 steps by editing only the faulty file. In 5 of the 7 flash-lite runs the agent opened the file that held the planted bug and still made no edit. Tool calls were reliable for both models.

These numbers show that the harness can score a fix and that two free small models fix very little here. They do not show any difference between cross-language and single-language bugs. The intervals overlap almost completely and there is only one fix. The model name is an alias that Google can repoint, so a rerun later may use a different model.

Raw rows are in `results/` and full transcripts are in `results/transcripts/`.

## Limitations

- Only 7 tasks, one trial each, and one weak model.
- Bugs are planted by simple edits, not real historical fixes. Subtle flips such as `>` to `>=` may be unusually hard.
- No python-only tasks came out of the planting step.
- Giving the agent the failing test names makes tasks easier than a vague bug report.
- The 30 step cap and the trimmed context may be too tight. A zero can come from the model, the tasks or the loop, and this run cannot separate them.
- The `opened the faulty file` label only checks that the file name appeared in a tool call. It does not prove the agent read the faulty lines.
- The test environment is memory constrained. Several tests fail on clean code in one long container run and are excluded from every task.
- Free tier providers may use prompts to improve their products. This is fine here because PJRmi is open source.

## Future scope

- Run the same tasks with a Gemini model on the free tier, using the resume feature to spread the runs over several days, and report both models side by side.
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
    scripts/                  loop.sh, analyze.py, show.py and helpers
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
```

## Environment notes

PJRmi's Python code needs `psutil`, its C extension needs the `py3c` header and the container must run with `--init`, otherwise a forked child process stays behind and one test fails. All three are handled in the Dockerfile and the sandbox.

## License

MIT for the harness code. PJRmi keeps its own license.
>>>>>>> c8bd0f8 (Add Gemini flash-lite results and update README)
