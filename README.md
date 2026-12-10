# Interop Agent Research

interop-agent-research is a small, reproducible benchmark that measures how well AI coding agents can find and fix bugs in software that spans two programming languages. It takes the open source project PJRmi, plants small bugs in its Java and Python code, gives an agent the failing tests inside a locked-down Docker sandbox and checks whether the agent's edit makes the original tests pass again. The main question is whether an agent copes as well when a bug sits on the other side of the Java and Python boundary from its failing test as it does when both are in the same language. It is an independent student project. The task set is small, so the results are a first look and not a general claim about AI coding agents.

[PJRmi](https://github.com/deshaw/pjrmi) is an open source library from D. E. Shaw & Co. that connects Python and Java. Its package description calls it remote method invocation between the two languages. Python code can call Java methods and Java code can call back into Python, with support for passing numerical data such as NumPy arrays across the boundary. It is built from a Java library, a small C++ extension and a Python package, all assembled with Gradle, and it is released under the BSD 3-Clause license. This project uses PJRmi unmodified as a git submodule.

A bridge between two languages is a good place to test an agent. A fault in the Java code that reads data sent from Python can surface as a failing Python test, and the reverse. The agent has to follow the failure across the boundary to find its cause, which is harder than fixing a bug next to its failing test.

Status as of early December 2026. The harness works end to end and has 17 tasks built from 14 planted bugs. With a limit of 60 steps and 10 kept tool outputs, Gemini flash-lite fixed 11 of the 17 tasks. On the 7 original tasks it fixed 3 under that setting against 1 with 30 steps and 3 kept outputs. Tasks whose failing test sits in a different language from the bug were fixed 4 of 8 times against 7 of 9 for same-language tasks, a gap that is not statistically solid at this size.

This is not affiliated with D. E. Shaw, and the firm has not reviewed it. The bugs are planted, not real historical regressions.

## What this project does

- Plants one-line bugs, such as a flipped comparison or a changed constant, in four PJRmi source files.
- Keeps a planted bug only if an existing test catches it and the failure repeats on a rerun.
- Turns each kept bug into one or two tasks, one entered through the failing Python tests and one through the failing Java tests. A task is labelled `cross` when the bug and the failing test are in different languages.
- Runs the agent in a fresh worktree and a container with no network, then scores it by rerunning the original failing tests on its edit.

## How it works

1. **Bug planting.** The tool makes small edits to conditions in four PJRmi source files, such as flipping `>` to `>=`, swapping `and` with `or` or adding one to a constant.
2. **Filtering.** A planted bug becomes a task only if an existing test catches it and the failure repeats on a rerun. Clean-code tests that already fail are excluded.
3. **Tasks.** One bug can give up to two tasks. One uses the failing Python tests as the entry point and one uses the failing Java tests. A task is labelled `cross` when the bug and the failing test are in different languages and `java` or `python` when they match.
4. **Sandbox.** Each run gets a fresh git worktree at the base commit and a Docker container with no network. Git does not work inside the container, so the agent cannot read the real fix from history.
5. **Agent.** The agent sees the failing test names and command, and has five tools (`search`, `read_file`, `edit_file`, `bash`, `write_file`). Two settings were run. The first gives 30 steps, keeps the last 3 tool outputs in view and caps the context at 13,000 characters. The second gives 60 steps, keeps the last 10 outputs and caps the context at 80,000 characters. Older tool outputs are replaced with a short stub.
6. **Scoring.** After the run, the original failing tests are run on the agent's version of the code. A task is fixed only if they pass. A run that ran out of steps still counts as fixed if its final edit passes.
7. **Resume.** Progress is saved after every agent step, so a run cut off by a quota limit resumes at the same step on the next launch.

## Results so far

Gemini flash-lite (alias `gemini-flash-lite-latest`) ran under two agent settings on the free tier. The first setting gave the agent 30 steps, kept the last 3 tool outputs in view and capped the context at 13,000 characters. The second gave 60 steps, kept the last 10 outputs and capped the context at 80,000 characters. All three changes were made together, so these results cannot say which one mattered. Qwen3.8-27B through the Groq free tier ran only under the first setting.

There are 17 tasks from 14 planted bugs. The first 7 tasks (6 bugs) are the original set. The other 10 (8 bugs) were planted later. Counts are by task and use the first run of each task under each setting. Under the first setting flash-lite ran each task twice and both runs gave the same outcome on every task.

| task | bug location | category | Qwen, 30 steps | flash-lite, 30 steps | flash-lite, 60 steps |
|---|---|---|---|---|---|
| mut_0433135_pythontest | PythonPickle.java:930 | cross | no | no | no |
| mut_1da3d5f_pythontest | PythonPickle.java:817 | cross | - | - | no |
| mut_4754ad3_pythontest | PythonPickle.java:991 | cross | - | - | fixed |
| mut_a0c3bc7_pythontest | PythonUnpickle.java:444 | cross | - | - | fixed |
| mut_af8d061_javatest | _util.py:106 | cross | - | - | fixed |
| mut_db08ed6_javatest | __init__.py:4321 | cross | no | no | fixed |
| mut_ec6d0df_pythontest | PythonUnpickle.java:1506 | cross | no | no | no |
| mut_eecf2db_pythontest | PythonUnpickle.java:586 | cross | no | no | no |
| mut_03bf2be_javatest | PythonUnpickle.java:1045 | java | no | no | fixed |
| mut_0433135_javatest | PythonPickle.java:930 | java | no | no | no |
| mut_1da3d5f_javatest | PythonPickle.java:817 | java | - | - | fixed |
| mut_3d69d74_javatest | PythonUnpickle.java:1234 | java | - | - | fixed |
| mut_4754ad3_javatest | PythonPickle.java:991 | java | - | - | fixed |
| mut_4a2d83a_javatest | PythonPickle.java:403 | java | - | - | fixed |
| mut_53bbaa6_javatest | PythonPickle.java:403 | java | no | fixed | fixed |
| mut_af43a75_javatest | PythonUnpickle.java:642 | java | - | - | fixed |
| mut_b06a685_javatest | PythonPickle.java:930 | java | - | - | no |

A task is `cross` when the bug and the failing test are in different languages and `java` when both are in Java. A dash means that model and setting did not run the task.

| model | setting | group | tasks | fixed | 95% interval | avg minutes | avg steps | avg tokens |
|---|---|---|---|---|---|---|---|---|
| Qwen3.8-27B | 30 steps, keep 3 | cross | 4 | 0 | 0% to 49% | 25 | 30.0 | 96,756 |
| Qwen3.8-27B | 30 steps, keep 3 | java | 3 | 0 | 0% to 56% | 25 | 30.0 | 96,308 |
| Qwen3.8-27B | 30 steps, keep 3 | all | 7 | 0 | 0% to 35% | 25 | 30.0 | 96,564 |
| flash-lite | 30 steps, keep 3 | cross | 4 | 0 | 0% to 49% | 8 | 30.0 | 74,118 |
| flash-lite | 30 steps, keep 3 | java | 3 | 1 | 6% to 79% | 6 | 25.3 | 55,062 |
| flash-lite | 30 steps, keep 3 | all | 7 | 1 | 3% to 51% | 7 | 28.0 | 65,952 |
| flash-lite | 60 steps, keep 10 | cross | 8 | 4 | 22% to 78% | 11 | 44.4 | 271,610 |
| flash-lite | 60 steps, keep 10 | java | 9 | 7 | 45% to 94% | 7 | 28.3 | 154,415 |
| flash-lite | 60 steps, keep 10 | all | 17 | 11 | 41% to 83% | 9 | 35.9 | 209,565 |

**The second setting fixed far more tasks.** Flash-lite fixed 1 of 7 tasks under the first setting and 11 of 17 under the second. On the 7 original tasks that ran under both settings it went from 1 fixed to 3 fixed and lost none. The two tasks it gained were `mut_03bf2be_javatest` and `mut_db08ed6_javatest`. This is the only like for like comparison of the settings, and it is small.

**The later tasks look easier.** The 10 tasks that ran only under the second setting were fixed 8 times, against 3 of 7 for the original tasks under the same setting (Fisher p of about 0.16). So the 11 of 17 headline overstates what the setting alone did.

**Memory probably mattered more than the step cap.** Nine of the 11 fixes used 30 steps or fewer, with a median of 18, so a 30 step cap alone would not have blocked most of them. The two longer fixes used 48 and 60 steps. Under the first setting the agent forgot what it had read and reread the same lines. This is a reading of the data and not a tested result.

**Cross against same language.** Under the second setting, cross tasks were fixed 4 of 8 times against 7 of 9 for java tasks (p of 0.335). Under the first setting flash-lite went 0 of 4 against 1 of 3 (p of 0.429) and Qwen went 0 of 4 against 0 of 3. The intervals overlap in every case, so the results do not show that cross-language bugs are harder.

**Entry language, an exploratory cut.** Grouping by the language of the failing test gives a larger gap. This cut was chosen after seeing the data, so treat it as a hint. Every Python-test task is a cross task with a Java bug, so entry language and bug direction cannot be separated here.

| failing test | tasks | fixed | 95% interval |
|---|---|---|---|
| Java test (9 java and 2 cross tasks) | 11 | 9 | 52% to 95% |
| Python test (all cross) | 6 | 2 | 10% to 70% |

The Fisher p for this split is about 0.11.

**Paired bugs.** Three bugs ran through both a Python test and a Java test under the second setting. One was fixed both ways, one only through the Java test and one neither way. The Python entry never did better than the Java entry.

**Why the unfixed runs failed.** The six unfixed runs under the second setting were read by hand, and all 17 runs under that setting were compared on simple counts. Four of the six never had the faulty line on screen. Three of those followed the symptom into the wrong place. One searched for `ArrayIndexOutOfBoundsException` 18 times and read only `PJRmi.java`. One made a speculative 28 line edit to `PJRmi.java` while the bug was in `PythonPickle.java`, and its build then failed. One chased the `STACK_GLOBAL` opcode when the bug was in a line reading loop. The fourth opened the right file and read other regions. Two runs did have the faulty line on screen and did not recognise it, one five times and one once at step 44. Five of the six unfixed runs made no edit at all. Ten of the 11 fixed runs made a single edit and one made two, which suggests that once the agent found the line the fix itself was easy. Locating the bug was the hard part.

Nine of the 11 fixes finished within 25 steps. The other two finished at steps 48 and 60, so a larger budget could rescue a few unfixed runs, but five of the six unfixed runs had made no edit by step 60. Java stack frames reached the agent in every Python-test task, with 4 to 13 frames in the first command output. Two unfixed Python-test tasks had 12 and 13 frames, the same as the two fixed ones, so missing stack frames do not explain why Python-test tasks fared worse. Reads with a malformed path, such as one ending in `}Nbsp;`, happened in 10 of the 17 runs, including 6 of the 11 fixed runs, so they waste steps but do not separate fixed from unfixed runs.

| | fixed, 11 runs | unfixed, 6 runs |
|---|---|---|
| median steps | 18 | 60 |
| searches, median (average) | 4 (10.7) | 38.5 (39.0) |
| file reads, average | 7.3 | 18.3 |
| edits, average | 1.1 | 0.7, five runs made none |
| test runs, average | 2.5 | 1.2 |
| runs that ran tests at least twice | 10 of 11 | 1 of 6 |
| runs with a malformed read path | 6 of 11 | 4 of 6 |

These differences are partly circular. Runs that did not find the bug kept searching until the step limit, and runs that made an edit re-ran the test to check it, so the table mostly describes what happens after an early success or failure and does not show what causes it. This is one person's reading of the transcripts and counts from them, not a systematic labelling.

**Effort.** Fixed runs took about 5 minutes, 23 steps and 110,000 tokens on average. Unfixed runs always used all 60 steps and took about 16 minutes and 392,000 tokens. Cross tasks averaged 44 steps and 272,000 tokens against 28 steps and 154,000 for java tasks. Minutes cover the whole run including the sandbox and scoring builds, so they do not measure model thinking time. A run counts as fixed if its final edit passes, even if it used all its steps, so the fix recorded at 60 steps may have been in place earlier.

**Qwen.** Qwen fixed 0 of 7 tasks under the first setting against 1 of 7 for flash-lite, which is not a meaningful gap. Its 25 minutes per run most likely reflects the token pacing needed for the Groq free tier and not the model's speed. It was not run under the second setting.

**What these results show.** The harness can score fixes, and with a larger step budget and more memory a small free model fixes most of these planted bugs. They do not show that cross-language bugs are harder, that the step limit caused the improvement or how any other model would perform.

`scripts/compare_all.py` prints these tables from the saved results. Raw rows are in `results/` and full transcripts are in `results/transcripts/`.

## Limitations

- There are 17 tasks from 14 bugs, one model under the second setting and one run per task under that setting. The intervals are wide.
- The second setting changed three things at once. These are the step limit from 30 to 60, the kept tool outputs from 3 to 10 and the context cap from 13,000 to 80,000 characters. Their separate effects are unknown.
- Only the 7 original tasks ran under both settings, so the like for like comparison is 1 fixed against 3. The 10 later tasks ran only under the second setting and look easier.
- Repeated runs of one task are not independent evidence. Under the first setting two runs of the same task gave the same outcome every time. Counts are by task and use the first run per setting.
- Bugs are planted by single token edits to conditions, not real historical regressions. A bug is kept only if an existing test catches it, which favors bugs with a strong test signal.
- 15 of the 17 tasks have their bug in `PythonPickle.java` or `PythonUnpickle.java`, so the results mostly describe pickling code.
- No task has both its bug and its failing test in Python. Six of the 8 cross tasks have a Java bug found from a Python test and 2 have a Python bug found from a Java test, so entry language and bug direction are tangled together.
- Giving the agent the failing test names makes tasks easier than a vague bug report.
- Qwen ran only under the first setting. Stronger Gemini models were overloaded or unavailable on the free tier on every attempt, so no stronger model was run.
- The runs happened over several days and used a model alias that Google can repoint. Qwen ran in November, flash-lite under the first setting on November 28 and 29 and under the second setting from December 2 to 5.
- Minutes include sandbox and scoring builds. Qwen's minutes also include token pacing for the Groq free tier.
- Six unfixed runs under the second setting were read and labelled informally by one person, and all 17 runs were compared on simple counts. Fixed runs were not read in detail. The failure patterns, the entry language gap and the line 930 cluster are exploratory.
- The test environment is memory constrained. Several tests fail on clean code in one long container run and are excluded from every task.
- Free tier providers may use prompts to improve their products. This is fine here because PJRmi is open source.

## Future scope

- Separate the three bundled changes by running 30 steps with 10 kept outputs and the large context cap, and 60 steps with 3 kept outputs.
- Repeat the second setting to measure its noise and rerun later to check for model alias drift.
- Run a stronger model under the second setting when availability and quota allow.
- Add more bugs, balanced across files and directions, including Python-only tasks, Python bugs found from Java tests and bugs mined from real PJRmi history.
- Run several independent attempts per task at a higher temperature to test whether early localisation is a matter of luck, and test a locating aid such as a context reset after 20 steps without an edit.
- Test how withholding the failing test names changes the results.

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
    scripts/                  lite.sh, compare_all.py, compare_settings.py, analyze.py, located.py and helpers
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
python -m interop_bench.auto mutate --repo ../pjrmi --mutants 14 --attempts 45
bash scripts/lite.sh        # resumable run at 60 steps, logs in logs/lite.log
python -m interop_bench.cli report
PYTHONPATH=. python scripts/compare_all.py
PYTHONPATH=. python scripts/analyze.py
PYTHONPATH=. python scripts/located.py
```
The first setting (30 steps, keep 3 outputs, 13,000 character cap) was run with `bash scripts/loop.sh` and the defaults in `.env.example`. `scripts/lite.sh` runs the second setting. It runs the existing tasks three times, plants bugs up to 14, runs the new tasks once and sets the model to flash-lite itself.

## Environment notes

PJRmi's Python code needs `psutil`, its C extension needs the `py3c` header and the container must run with `--init`, otherwise a forked child process stays behind and one test fails. All three are handled in the Dockerfile and the sandbox.

## License

MIT for the harness code. PJRmi keeps its own license.
