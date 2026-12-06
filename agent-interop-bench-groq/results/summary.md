## Results by category

| model | category | runs | resolved | 95% CI | no_patch | step_limit | tool_error | avg bad calls | avg steps | avg patch lines | avg gold lines | avg tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini-flash-lite-latest | all | 30 | 43% | 27% to 61% | 0 | 17 | 0 | 0.0 | 31.2 | 1.5 | 13.0 | 135,888 |
| gemini-flash-lite-latest | synthetic/cross | 16 | 25% | 10% to 49% | 0 | 12 | 0 | 0.0 | 37.2 | 1.6 | 13.0 | 172,507 |
| gemini-flash-lite-latest | synthetic/java | 14 | 64% | 39% to 84% | 0 | 5 | 0 | 0.0 | 24.4 | 1.4 | 13.0 | 94,038 |
| qwen/qwen3.8-27b | all | 7 | 0% | 0% to 35% | 0 | 7 | 0 | 0.4 | 30.0 | 0.0 | 13.0 | 96,564 |
| qwen/qwen3.8-27b | synthetic/cross | 4 | 0% | 0% to 49% | 0 | 4 | 0 | 0.5 | 30.0 | 0.0 | 13.0 | 96,756 |
| qwen/qwen3.8-27b | synthetic/java | 3 | 0% | 0% to 56% | 0 | 3 | 0 | 0.3 | 30.0 | 0.0 | 13.0 | 96,308 |

## Per task

| task | category | model | passes | statuses |
|---|---|---|---|---|
| mut_03bf2be_javatest | java | gemini-flash-lite-latest | 1/3 | step_limit, step_limit, resolved |
| mut_03bf2be_javatest | java | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_0433135_javatest | java | gemini-flash-lite-latest | 0/3 | step_limit, step_limit, step_limit |
| mut_0433135_javatest | java | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_0433135_pythontest | cross | gemini-flash-lite-latest | 0/3 | step_limit, step_limit, step_limit |
| mut_0433135_pythontest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_1da3d5f_javatest | java | gemini-flash-lite-latest | 1/1 | resolved |
| mut_1da3d5f_pythontest | cross | gemini-flash-lite-latest | 0/1 | step_limit |
| mut_3d69d74_javatest | java | gemini-flash-lite-latest | 1/1 | resolved |
| mut_4754ad3_javatest | java | gemini-flash-lite-latest | 1/1 | resolved |
| mut_4754ad3_pythontest | cross | gemini-flash-lite-latest | 1/1 | resolved |
| mut_4a2d83a_javatest | java | gemini-flash-lite-latest | 1/1 | resolved |
| mut_53bbaa6_javatest | java | gemini-flash-lite-latest | 3/3 | resolved, resolved, resolved |
| mut_53bbaa6_javatest | java | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_a0c3bc7_pythontest | cross | gemini-flash-lite-latest | 1/1 | resolved |
| mut_af43a75_javatest | java | gemini-flash-lite-latest | 1/1 | resolved |
| mut_af8d061_javatest | cross | gemini-flash-lite-latest | 1/1 | resolved |
| mut_db08ed6_javatest | cross | gemini-flash-lite-latest | 1/3 | step_limit, step_limit, resolved |
| mut_db08ed6_javatest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_ec6d0df_pythontest | cross | gemini-flash-lite-latest | 0/3 | step_limit, step_limit, step_limit |
| mut_ec6d0df_pythontest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |
| mut_eecf2db_pythontest | cross | gemini-flash-lite-latest | 0/3 | step_limit, step_limit, step_limit |
| mut_eecf2db_pythontest | cross | qwen/qwen3.8-27b | 0/1 | step_limit |

## Failed runs to read by hand

- mut_03bf2be_javatest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_03bf2be_javatest_t0.json
- mut_0433135_javatest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_0433135_javatest_t0.json
- mut_0433135_pythontest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_0433135_pythontest_t0.json
- mut_db08ed6_javatest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_db08ed6_javatest_t0.json
- mut_ec6d0df_pythontest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_ec6d0df_pythontest_t0.json
- mut_eecf2db_pythontest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_eecf2db_pythontest_t0.json
- mut_03bf2be_javatest trial 1 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_03bf2be_javatest_t1.json
- mut_0433135_javatest trial 1 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_0433135_javatest_t1.json
- mut_0433135_pythontest trial 1 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_0433135_pythontest_t1.json
- mut_db08ed6_javatest trial 1 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_db08ed6_javatest_t1.json
- mut_ec6d0df_pythontest trial 1 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_ec6d0df_pythontest_t1.json
- mut_eecf2db_pythontest trial 1 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_eecf2db_pythontest_t1.json
- mut_0433135_javatest trial 2 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_0433135_javatest_t2.json
- mut_0433135_pythontest trial 2 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_0433135_pythontest_t2.json
- mut_ec6d0df_pythontest trial 2 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_ec6d0df_pythontest_t2.json
- mut_eecf2db_pythontest trial 2 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_eecf2db_pythontest_t2.json
- mut_1da3d5f_pythontest trial 0 (step_limit) results/transcripts/gemini-flash-lite-latest/mut_1da3d5f_pythontest_t0.json
- mut_03bf2be_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_03bf2be_javatest_t0.json
- mut_0433135_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_0433135_javatest_t0.json
- mut_0433135_pythontest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_0433135_pythontest_t0.json
- mut_53bbaa6_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_53bbaa6_javatest_t0.json
- mut_db08ed6_javatest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_db08ed6_javatest_t0.json
- mut_ec6d0df_pythontest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_ec6d0df_pythontest_t0.json
- mut_eecf2db_pythontest trial 0 (step_limit) results/transcripts/qwen/qwen3.8-27b/mut_eecf2db_pythontest_t0.json
