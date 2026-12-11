# Report specification

The text report summarises the run, lists issues by type and reports files that could not be analyzed.

## Text report includes issue breakdown and failures

tags: report

* Given the source file "specs/data/one_param.py"
* When it is analyzed
* When a text report is generated with failure "broken.py" and error "invalid syntax"
* Then the report contains "ISSUES BY TYPE"
* Then the report contains "missing_param_hint"
* Then the report contains "FILES NOT ANALYZED (1)"
* Then the report contains "broken.py: invalid syntax"
