## Findings for gemini-flash-lite-latest
14 runs on 7 stable tasks. Dropped as unstable none

| task | bug location | category | outcome | opened faulty file | steps | bad calls | files edited |
|---|---|---|---|---|---|---|---|
| mut_0433135_pythontest | PythonPickle.java:930 | cross | never opened the faulty file | no | 30 | 0 | - |
| mut_0433135_pythontest | PythonPickle.java:930 | cross | never opened the faulty file | no | 30 | 0 | - |
| mut_db08ed6_javatest | __init__.py:4321 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_db08ed6_javatest | __init__.py:4321 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_ec6d0df_pythontest | PythonUnpickle.java:1506 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_ec6d0df_pythontest | PythonUnpickle.java:1506 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_eecf2db_pythontest | PythonUnpickle.java:586 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_eecf2db_pythontest | PythonUnpickle.java:586 | cross | found the file, made no edit | yes | 30 | 0 | - |
| mut_03bf2be_javatest | PythonUnpickle.java:1045 | java | found the file, made no edit | yes | 30 | 0 | - |
| mut_03bf2be_javatest | PythonUnpickle.java:1045 | java | found the file, made no edit | yes | 30 | 0 | - |
| mut_0433135_javatest | PythonPickle.java:930 | java | found the file, made no edit | yes | 30 | 0 | - |
| mut_0433135_javatest | PythonPickle.java:930 | java | found the file, made no edit | yes | 30 | 0 | - |
| mut_53bbaa6_javatest | PythonPickle.java:403 | java | fixed | yes | 16 | 0 | PythonPickle.java |
| mut_53bbaa6_javatest | PythonPickle.java:403 | java | fixed | yes | 11 | 0 | PythonPickle.java |

## By category

| category | runs | fixed | 95% CI | opened faulty file |
|---|---|---|---|---|
| cross | 8 | 0 | 0% to 32% | 6 of 8 |
| java | 6 | 2 | 10% to 70% | 6 of 6 |

## Outcome counts

- cross found the file, made no edit 6
- cross never opened the faulty file 2
- java fixed 2
- java found the file, made no edit 4
