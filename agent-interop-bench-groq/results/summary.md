## Results by category

| model | category | runs | resolved | 95% CI | no_patch | step_limit | tool_error | avg bad calls | avg steps | avg patch lines | avg gold lines | avg tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3.8-27b | all | 7 | 0% | 0% to 35% | 0 | 7 | 0 | 0.4 | 30.0 | 0.0 | 13.0 | 96,564 |
| qwen/qwen3.8-27b | synthetic/cross | 4 | 0% | 0% to 49% | 0 | 4 | 0 | 0.5 | 30.0 | 0.0 | 13.0 | 96,756 |
| qwen/qwen3.8-27b | synthetic/java | 3 | 0% | 0% to 56% | 0 | 3 | 0 | 0.3 | 30.0 | 0.0 | 13.0 | 96,308 |

## Per task

| task | category | model | passes | statuses |
|---|---|---|---|---|
| mut_03bf2be_javatest | java | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_0433135_javatest | java | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_0433135_pythontest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_53bbaa6_javatest | java | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_db08ed6_javatest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_ec6d0df_pythontest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_eecf2db_pythontest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |

## Failed runs to read by hand

- mut_03bf2be_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_03bf2be_javatest_t0.json
- mut_0433135_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_0433135_javatest_t0.json
- mut_0433135_pythontest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_0433135_pythontest_t0.json
- mut_53bbaa6_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_53bbaa6_javatest_t0.json
- mut_db08ed6_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_db08ed6_javatest_t0.json
- mut_ec6d0df_pythontest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_ec6d0df_pythontest_t0.json
- mut_eecf2db_pythontest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_eecf2db_pythontest_t0.json
