# Python Code-Quality & Documentation Analyzer

A developer utility that scans Python source files and produces a code-quality and
documentation report. It counts functions, classes and imports, flags missing docstrings,
missing type hints and a few simple quality issues, scores each file, and gives improvement
suggestions. A Streamlit dashboard shows the results with Plotly gauges and lets you download
the text report. Tests are written in [Gauge](https://gauge.org) (Python).

## Objective

- Scan selected `.py` files or folders.
- Detect missing docstrings and type hints, plus simple quality issues, using practical rules.
- Count functions, classes and imports.
- Produce a quality summary as a text report.
- Give improvement suggestions (see *AI assistance* below).
- Log every run to a file.

## Setup

Requirements: Python 3.10+, the Gauge CLI (only for the tests), and the packages in `requirements.txt`.

```powershell
cd project
python -m pip install -r requirements.txt
```

Install the Gauge CLI and its Python plugin once (Windows, PowerShell):

```powershell
gauge install python
```

If `gauge` is not on your PATH, install it from https://docs.gauge.org/getting_started/installing-gauge
(the Windows zip works; add its folder to PATH).

No API keys or network access are needed to run the analyzer.

## Commands

```powershell
# 1. Run the Gauge test suite (13 scenarios)
gauge run specs

# 2. Analyze the sample files from the command line (writes reports\ and logs\app.log)
python main.py sample_files

# 3. Analyze a folder recursively or several paths, without generated test files
python main.py path\to\package other_file.py --output out --log logs\run.log --no-tests

# 4. Start the Streamlit dashboard, then open the URL shown (usually http://localhost:8501)
python -m streamlit run app.py
```

The CLI exits with `0` when at least one file was analyzed and `1` when no `.py` files were found.

## Dashboard

In the sidebar, choose **Sample files** or **Upload my files** (`.py` only), then click
**Run analysis**. The results page has:

- An average quality gauge and KPI cards for files, functions, classes and issues.
- One gauge per file, and a bar chart of issues by type (**Overview** tab).
- A filterable issue table by severity and file (**Issues** tab).
- Suggestions per file, with a priority warning for low scores (**Suggestions** tab).
- A per-file metrics table and the list of files that could not be analyzed (**Files** tab).
- A preview of the text report (**Report preview** tab).
- One **Download text report** button.

Uploaded files are analyzed in a temporary folder that is deleted after the run.

## Outputs

| File | Contents |
|------|----------|
| `reports/quality_report.txt` | Overall summary, issues by type, per-file details, files not analyzed |
| `reports/generated_tests/test_<name>_generated.py` | Generated contract tests from the CLI, one module per source file |
| `logs/app.log` | Application log (appended on every run, CLI and dashboard) |

The dashboard downloads only the text report. It does not write the generated tests.

## Tests (Gauge)

```text
specs/
  analyzer.spec   7 scenarios: docstrings, type hints, counts, scoring, rules
  scanner.spec    2 scenarios: folder skipping, no duplicate files
  assistant.spec  3 scenarios: suggestions and generated contract tests
  report.spec     1 scenario: text report content
specs/data/       small fixture .py files (copied to a temp folder for each run)
step_impl/        Python step implementations (quality_steps.py)
```

Run them with `gauge run specs`. Each scenario copies its fixture files to a temporary
folder, so the fixtures are never changed.

## Project layout

| Module | Responsibility |
|--------|----------------|
| `main.py` | CLI entry point and pipeline |
| `app.py` | Streamlit dashboard |
| `scanner.py` | File and folder discovery (skips `.venv`, `__pycache__`, etc.) |
| `analyzer.py` | AST-based metrics and rules (`CodeAnalyzer`) |
| `models.py` | `AnalysisResult` data class |
| `assistant.py` | Improvement suggestions and contract-test generation (`ImprovementAssistant`) |
| `report_generator.py` | Text report (`ReportGenerator`) |
| `logger_setup.py` | Logging configuration |
| `sample_files/` | Sample inputs with deliberate documentation and quality gaps |
| `specs/`, `step_impl/`, `env/`, `manifest.json` | Gauge test project |
| `ai_evidence/` | Prompts used and suggestions reviewed |

## Rules and scoring

| Rule | Severity | Penalty | Meaning |
|------|----------|---------|---------|
| `missing_docstring` | high | 5 | Public class or function has no docstring (dunder methods exempt) |
| `missing_param_hint` | medium | 3 | Parameter has no type annotation (`self` / `cls` skipped) |
| `missing_return_hint` | medium | 3 | No return annotation (`__init__` exempt) |
| `mutable_default` | medium | 3 | Default argument is a list, dict or set literal |
| `bare_except` | medium | 3 | `except:` with no exception type |
| `missing_module_docstring` | low | 1 | Module has no docstring |
| `too_many_arguments` | low | 1 | Function takes more than 5 parameters |
| `long_function` | low | 1 | Function body is longer than 50 lines |

Score = `max(0, 100 - sum of penalties)`. The thresholds (5 parameters, 50 lines, and the
penalty weights) are design choices made for this tool, not standard values. Files scoring
below 60 get a priority line in the suggestions. Gauge colours: green 80+, amber 60-79, red below 60.

## Sample output

From `python main.py sample_files`:

```
Analyzed 2 file(s); 0 failed.
  sample1.py: Functions=4, Classes=1, Imports=1, Issues=15, Score=49/100
  sample2.py: Functions=7, Classes=2, Imports=2, Issues=20, Score=34/100
Text report:  reports\quality_report.txt
Generated tests: ...\reports\generated_tests\test_sample1_generated.py
Generated tests: ...\reports\generated_tests\test_sample2_generated.py
Log file:     ...\logs\app.log
```

From `gauge run specs`:

```
Specifications:	4 executed	4 passed	0 failed	0 skipped
Scenarios:	13 executed	13 passed	0 failed	0 skipped
```

## AI assistance: what it is and is not

The improvement and test-generation step is **an offline, rule-based assistant, not a
large language model**. The project was built without API keys, so no LLM is called.
`ImprovementAssistant` maps each issue type to fixed advice text and writes contract tests
that check that each public function still exists with the same parameter names.

If an LLM is wanted later, the `suggest_improvements` method is the place to plug one in.

## Limitations

- Rules are syntactic (AST based). They do not check types or runtime behaviour.
- Generated contract tests only check the signature of each public function. They do not check results.
- Generated tests import the source by relative path, so they are meant to be run from
  the `reports/generated_tests/` location produced by the CLI.
- The Gauge CLI run may download the `html-report` and `screenshot` plugins on first use. The project does not use them.
