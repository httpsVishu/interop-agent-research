## Findings for qwen/qwen3.8-27b
7 runs on 7 stable tasks. Dropped as unstable none

| task | bug location | category | outcome | opened faulty file | steps | bad calls | files edited |
|---|---|---|---|---|---|---|---|
| mut_0433135_pythontest | PythonPickle.java:930 | cross | never opened the faulty file | no | 30 | 2 | - |
| mut_db08ed6_javatest | __inwit__.py:4321 | cross | never opened the faulty file | no | 30 | 0 | - |
| mut_ec6d0df_pythontest | PythonUnpickle.java:1506 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_eecf2db_pythontest | PythonUnpickle.java:586 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_03bf2be_javatest | PythonUnpickle.java:1045 | java | found the file, made no edit | yes | 30 | 0 | - |
| mut_0433135_javatest | PythonPickle.java:930 | java | found the file, made no edit | yes | 30 | 1 | - |
| mut_53bbaa6_javatest | PythonPickle.java:403 | java | never opened the faulty file | no | 30 | 0 | - |

## By category

| category | runs | fixed | 95% CI | opened faulty file |
|---|---|---|---|---|
| cross | 4 | 0 | 0% to 49% | 2 of 4 |
| java | 3 | 0 | 0% to 56% | 2 of 3 |

## Outcome counts

- cross found the file, made no edit 2
- cross never opened the faulty file 2
- java found the file, made no edit 2
- java never opened the faulty file 1
