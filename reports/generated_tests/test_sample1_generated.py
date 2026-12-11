"""Contract tests generated for sample1.py by the code-quality utility.

Each test asserts that a public definition still exists. Regenerate with main.py
instead of editing this file by hand.
"""
import importlib.util
import inspect
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / '../../sample_files/sample1.py').resolve()
_spec = importlib.util.spec_from_file_location('analysed_module', SOURCE)
target = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(target)


def _params(obj):
    return list(inspect.signature(obj).parameters)


def test_average_signature():
    assert callable(target.average)
    assert _params(target.average) == ['scores']


def test_load_scores_signature():
    assert callable(target.load_scores)
    assert _params(target.load_scores) == ['path', 'default']


def test_Student_class_exists():
    assert inspect.isclass(target.Student)


def test_Student_grade_signature():
    assert callable(target.Student.grade)
    assert _params(target.Student.grade) == ['self']
