"""Gauge step implementations for the analyzer, scanner, assistant and report specifications."""
import importlib.util
import shutil
import sys
import tempfile
from pathlib import Path

from getgauge.python import after_scenario, data_store, step

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analyzer import CodeAnalyzer  # noqa: E402
from assistant import ImprovementAssistant  # noqa: E402
from report_generator import ReportGenerator  # noqa: E402
from scanner import FileScanner  # noqa: E402


def _tmp() -> Path:
    if "tmp" not in data_store.scenario:
        data_store.scenario["tmp"] = Path(tempfile.mkdtemp(prefix="gauge_cqa_"))
    return data_store.scenario["tmp"]


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _result():
    return data_store.scenario["result"]


@after_scenario
def _remove_temp_files():
    if "tmp" in data_store.scenario:
        shutil.rmtree(data_store.scenario["tmp"], ignore_errors=True)


# --- Arrange -----------------------------------------------------------------

@step("Given the source file <relative_path>")
def stage_source_file(relative_path):
    """Copy a fixture into a temp folder so tests never modify the fixtures."""
    source = Path(ROOT, relative_path)
    target = _tmp() / source.name
    shutil.copy(source, target)
    data_store.scenario["source"] = str(target)


@step("Given a source file with a function of <count> statements")
def source_with_long_function(count):
    lines = ['"""Doc."""', "", "", "def long_one() -> None:", '    """Doc."""']
    lines += [f"    x{i} = {i}" for i in range(int(count))]
    data_store.scenario["source"] = str(_write(_tmp() / "long.py", "\n".join(lines) + "\n"))


@step("Given a source file with <count> undocumented functions each taking <params> untyped parameters")
def source_with_undocumented_functions(count, params):
    names = ", ".join(f"p{j}" for j in range(int(params)))
    text = "\n".join(f"def f{i}({names}):\n    pass\n" for i in range(int(count)))
    data_store.scenario["source"] = str(_write(_tmp() / "functions.py", text))


@step("Given a folder with a valid module and a module with a syntax error")
def folder_with_valid_and_broken_module():
    good = _write(_tmp() / "good.py", '"""Doc."""\n')
    broken = _write(_tmp() / "broken.py", "def oops(:\n")
    data_store.scenario["files"] = [str(good), str(broken)]


@step("Given a path to a file that does not exist")
def missing_source_path():
    data_store.scenario["source"] = str(_tmp() / "absent.py")


@step('Given a folder tree with a module in <package> and modules in <excluded> and <cache>')
def folder_tree(package, excluded, cache):
    tree = _tmp() / "tree"
    _write(tree / package / "core.py", "")
    for name in (excluded, cache):
        _write(tree / name / "ignored.py", "")
    data_store.scenario["tree"] = str(tree)


@step("Given a folder containing <first> and <second>")
def folder_with_two_files(first, second):
    folder = _tmp() / "selection"
    _write(folder / first, "")
    _write(folder / second, "")
    data_store.scenario["folder"] = str(folder)


# --- Act ---------------------------------------------------------------------

@step("When it is analyzed")
def analyze_source():
    try:
        data_store.scenario["result"] = CodeAnalyzer().analyze(data_store.scenario["source"])
    except Exception as exc:
        data_store.scenario["error"] = exc


@step("When both files are analyzed together")
def analyze_both_files():
    analyzer = CodeAnalyzer()
    results = analyzer.analyze_multiple(data_store.scenario["files"])
    data_store.scenario["analyzed"] = [r.file_name for r in results]
    data_store.scenario["failures"] = analyzer.failures


@step("When suggestions are generated")
def generate_suggestions():
    data_store.scenario["suggestions"] = ImprovementAssistant().suggest_improvements(_result())


@step("When a contract test module is generated")
def generate_contract_tests():
    data_store.scenario["test_file"] = str(
        ImprovementAssistant().write_test_module(data_store.scenario["source"], _tmp() / "gen"))


@step("When the source file gains a third parameter")
def change_signature():
    _write(Path(data_store.scenario["source"]),
           "def add(a: int, b: int, c: int) -> int:\n    return a + b + c\n")


@step("When the generated tests are run")
def run_generated_tests():
    spec = importlib.util.spec_from_file_location("generated_tests", data_store.scenario["test_file"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    outcomes = {}
    for name in sorted(n for n in dir(module) if n.startswith("test_")):
        try:
            getattr(module, name)()
            outcomes[name] = "passed"
        except AssertionError:
            outcomes[name] = "failed"
    data_store.scenario["outcomes"] = outcomes


@step("When the folder is scanned")
def scan_folder():
    found = FileScanner().get_python_files(data_store.scenario["tree"])
    data_store.scenario["found"] = [Path(p).name for p in found]


@step("When the folder and its files are collected together")
def collect_folder_and_files():
    folder = Path(data_store.scenario["folder"])
    selected = FileScanner().collect([str(folder), str(folder / "a.py"), str(folder / "notes.txt")])
    data_store.scenario["found"] = [Path(p).name for p in selected]


@step("When a text report is generated with failure <path> and error <message>")
def generate_text_report(path, message):
    reporter = ReportGenerator(str(_tmp() / "out"))
    report = reporter.generate_text_report([_result()], "report.txt", failures=[(path, message)])
    data_store.scenario["report_text"] = Path(report).read_text(encoding="utf-8")


# --- Assert: analysis --------------------------------------------------------

@step("Then the function count is <count>")
def assert_function_count(count):
    assert _result().functions == int(count)


@step("Then the class count is <count>")
def assert_class_count(count):
    assert _result().classes == int(count)


@step("Then the import count is <count>")
def assert_import_count(count):
    assert _result().imports == int(count)


@step("Then there are no issues")
def assert_no_issues():
    assert _result().issues == []


@step("Then the quality score is <score>")
def assert_score(score):
    assert _result().score == int(score)


@step("Then the score is below <limit>")
def assert_score_below(limit):
    assert _result().score < int(limit)


@step("Then the score is an integer")
def assert_score_is_integer():
    assert isinstance(_result().score, int)


@step("Then the file has no main guard")
def assert_no_main_guard():
    assert _result().has_main is False


@step('Then the issue type <kind> appears <times> times')
def assert_issue_count(kind, times):
    found = [issue["type"] for issue in _result().issues]
    assert found.count(kind) == int(times), f"{kind}: {found}"


@step("Then the issue type <kind> does not appear")
def assert_issue_absent(kind):
    assert kind not in [issue["type"] for issue in _result().issues]


@step("Then the analyzed file names are <name>")
def assert_analyzed_names(name):
    assert data_store.scenario["analyzed"] == [name]


@step("Then the number of recorded failures is <count>")
def assert_failure_count(count):
    assert len(data_store.scenario["failures"]) == int(count)
    assert data_store.scenario["failures"][0][0] == data_store.scenario["files"][1]


@step("Then analysis fails with <error_type>")
def assert_analysis_error(error_type):
    assert type(data_store.scenario["error"]).__name__ == error_type


# --- Assert: suggestions and generated tests ---------------------------------

@step("Then the parameter-hint suggestion count is <count>")
def assert_parameter_suggestions(count):
    hints = [s for s in data_store.scenario["suggestions"] if "Annotate the parameters" in s]
    assert len(hints) == int(count)


@step("Then a priority suggestion is included")
def assert_priority_suggestion():
    assert any(s.startswith("Priority:") for s in data_store.scenario["suggestions"])


@step("Then the generated test names are <names>")
def assert_generated_names(names):
    assert list(data_store.scenario["outcomes"]) == [names]


@step("Then every generated test passes")
def assert_generated_pass():
    assert all(v == "passed" for v in data_store.scenario["outcomes"].values())


@step("Then the generated test <name> fails")
def assert_generated_fails(name):
    assert data_store.scenario["outcomes"][name] == "failed"


# --- Assert: scanner and report ----------------------------------------------

@step("Then the found file names are <name>")
def assert_found_names(name):
    assert data_store.scenario["found"] == [name]


@step("Then the report contains <text>")
def assert_report_contains(text):
    assert text in data_store.scenario["report_text"]
