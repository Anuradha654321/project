"""Offline improvement assistant: turns analysis results into suggestions and generated tests.

No external AI service or API key is used. Suggestions come from a knowledge base keyed by issue
type, and test modules are generated from the parsed signatures of the analysed file.
"""
import ast
import logging
import os
from pathlib import Path
from typing import Dict, List, Union

from models import AnalysisResult

logger = logging.getLogger(__name__)

ADVICE: Dict[str, str] = {
    'missing_module_docstring': "Add a module docstring at the top describing the file's purpose.",
    'missing_docstring': "Add a docstring that states what it does, its arguments and its return value.",
    'missing_param_hint': "Annotate the parameters with types, e.g. 'name: str'.",
    'missing_return_hint': "Add a return annotation, e.g. '-> int', or '-> None' when nothing is returned.",
    'too_many_arguments': "Group related parameters into a dataclass or a single options object.",
    'long_function': "Split the function into smaller helpers, each with one responsibility.",
    'bare_except': "Catch specific exceptions (e.g. ValueError) instead of a bare 'except:'.",
    'mutable_default': "Use None as the default and create the list/dict/set inside the function body.",
}
GENERIC_ADVICE = "Review this issue manually and address it."
LOW_SCORE_THRESHOLD = 60


class ImprovementAssistant:
    """Produces improvement suggestions and contract tests for analysed Python files."""

    def suggest_improvements(self, result: AnalysisResult) -> List[str]:
        """
        Suggest concrete fixes for an analysis result, one per (issue type, element) pair.

        Args:
            result: Analysis result for a single file

        Returns:
            Ordered list of human-readable suggestions
        """
        suggestions: List[str] = []
        if result.score < LOW_SCORE_THRESHOLD:
            suggestions.append(f"Priority: score is {result.score}/100; fix high and medium severity items first.")

        seen = set()
        for issue in result.issues:
            key = (issue['type'], issue['element'])
            if key in seen:
                continue
            seen.add(key)
            advice = ADVICE.get(issue['type'], GENERIC_ADVICE)
            suggestions.append(f"Line {issue['line']} ({issue['element']}): {advice}")

        logger.info("Generated %d suggestions for %s", len(suggestions), result.file_name)
        return suggestions

    def write_test_module(self, source_path: Union[str, Path], output_dir: Union[str, Path]) -> Path:
        """
        Generate pytest contract tests for the public API of a source file and write them to disk.

        Each public top-level function and class, and each public undecorated method, gets a test that
        checks it still exists and keeps its parameter list.

        Args:
            source_path: Python file whose public API is tested
            output_dir: Directory for the generated test module

        Returns:
            Path of the written test file
        """
        source = Path(source_path).resolve()
        out_dir = Path(output_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        tree = ast.parse(source.read_text(encoding='utf-8'), filename=str(source))
        relative_source = Path(os.path.relpath(source, out_dir)).as_posix()

        body: List[str] = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and self._is_public_callable(node):
                body.append(self._function_test(node.name, node.name, node))
            elif isinstance(node, ast.ClassDef) and not node.name.startswith('_'):
                body.append(self._class_test(node))

        test_path = out_dir / f"test_{source.stem}_generated.py"
        test_path.write_text(self._module_header(source.name, relative_source) + "".join(body), encoding='utf-8')
        logger.info("Generated %d contract tests in %s", len(body), test_path)
        return test_path

    @staticmethod
    def _is_public_callable(node: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> bool:
        """Return True for public, undecorated functions and methods."""
        return not node.name.startswith('_') and not node.decorator_list

    def _class_test(self, node: ast.ClassDef) -> str:
        """Build the existence test for a class plus signature tests for its public methods."""
        parts = [f"\n\ndef test_{node.name}_class_exists():\n"
                 f"    assert inspect.isclass(target.{node.name})\n"]
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and self._is_public_callable(item):
                parts.append(self._function_test(f"{node.name}_{item.name}", f"{node.name}.{item.name}", item))
        return "".join(parts)

    @staticmethod
    def _function_test(test_stem: str, attribute_path: str,
                       node: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> str:
        """Build a test asserting that the function exists and keeps its parameter names."""
        return (f"\n\ndef test_{test_stem}_signature():\n"
                f"    assert callable(target.{attribute_path})\n"
                f"    assert _params(target.{attribute_path}) == {_parameter_names(node)!r}\n")

    @staticmethod
    def _module_header(source_name: str, relative_source: str) -> str:
        """Return the fixed preamble of a generated test module, which loads the source file by path."""
        return (
            f'"""Contract tests generated for {source_name} by the code-quality utility.\n'
            "\n"
            "Each test asserts that a public definition still exists. Regenerate with main.py\n"
            "instead of editing this file by hand.\n"
            '"""\n'
            "import importlib.util\n"
            "import inspect\n"
            "from pathlib import Path\n"
            "\n"
            f"SOURCE = (Path(__file__).resolve().parent / {relative_source!r}).resolve()\n"
            "_spec = importlib.util.spec_from_file_location('analysed_module', SOURCE)\n"
            "target = importlib.util.module_from_spec(_spec)\n"
            "_spec.loader.exec_module(target)\n"
            "\n"
            "\n"
            "def _params(obj):\n"
            "    return list(inspect.signature(obj).parameters)\n"
        )


def _parameter_names(node: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> List[str]:
    """Return parameter names in signature order, including self/cls and *args/**kwargs."""
    args = node.args
    names = [a.arg for a in args.posonlyargs + args.args]
    if args.vararg:
        names.append(args.vararg.arg)
    names += [a.arg for a in args.kwonlyargs]
    if args.kwarg:
        names.append(args.kwarg.arg)
    return names
