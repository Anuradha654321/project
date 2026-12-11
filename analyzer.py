import ast
import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union

from models import AnalysisResult

SEVERITY_PENALTY = {'high': 5, 'medium': 3, 'low': 1}
MAX_FUNCTION_LINES = 50
MAX_ARGUMENTS = 5
DefinitionNode = Union[ast.FunctionDef, ast.AsyncFunctionDef]


class _DefinitionCollector(ast.NodeVisitor):
    """Walks a module once, recording functions, classes, imports and bare excepts with qualified names."""

    def __init__(self) -> None:
        self.scope: List[Tuple[str, bool]] = []  # (name, is_class)
        self.functions: List[Tuple[DefinitionNode, str, bool]] = []  # (node, qualname, is_method)
        self.classes: List[Tuple[ast.ClassDef, str]] = []
        self.bare_excepts: List[Tuple[ast.ExceptHandler, str]] = []
        self.imports = 0

    def _qualname(self, name: str) -> str:
        return '.'.join([n for n, _ in self.scope] + [name])

    def _current_scope(self) -> str:
        return '.'.join(n for n, _ in self.scope) or '<module>'

    def visit_Import(self, node: ast.Import) -> None:
        self.imports += 1
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.imports += 1
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.classes.append((node, self._qualname(node.name)))
        self.scope.append((node.name, True))
        self.generic_visit(node)
        self.scope.pop()

    def _visit_function(self, node: DefinitionNode) -> None:
        is_method = bool(self.scope) and self.scope[-1][1]
        self.functions.append((node, self._qualname(node.name), is_method))
        self.scope.append((node.name, False))
        self.generic_visit(node)
        self.scope.pop()

    visit_FunctionDef = _visit_function
    visit_AsyncFunctionDef = _visit_function

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.bare_excepts.append((node, self._current_scope()))
        self.generic_visit(node)


class CodeAnalyzer:
    """Analyzes Python source files for code quality metrics and documentation."""

    def __init__(self) -> None:
        """Initialize the CodeAnalyzer."""
        self.logger = logging.getLogger(__name__)
        self.failures: List[Tuple[str, str]] = []  # (file path, error message)

    def analyze(self, file_path: Union[str, Path]) -> AnalysisResult:
        """
        Analyze a Python file for code quality metrics.

        Args:
            file_path: Path to the Python file to analyze

        Returns:
            AnalysisResult object containing analysis details

        Raises:
            FileNotFoundError: If the file doesn't exist
            SyntaxError: If the file contains invalid Python syntax
            UnicodeDecodeError: If the file is not valid UTF-8
        """
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        source_code = path.read_text(encoding='utf-8')
        try:
            tree = ast.parse(source_code, filename=str(path))
        except SyntaxError as exc:
            self.logger.error("Syntax error in %s: %s", path, exc)
            raise

        collector = _DefinitionCollector()
        collector.visit(tree)

        issues: List[Dict[str, Any]] = []
        self._check_module(tree, issues)
        for node, qualname in collector.classes:
            self._check_class(node, qualname, issues)
        for node, qualname, is_method in collector.functions:
            self._check_function(node, qualname, is_method, issues)
        for node, scope in collector.bare_excepts:
            issues.append(self._issue('bare_except', 'medium', node.lineno, scope,
                                      f"Bare 'except:' in '{scope}' catches every exception, including KeyboardInterrupt."))

        score = max(0, 100 - sum(SEVERITY_PENALTY.get(issue['severity'], 0) for issue in issues))
        self.logger.info("Analysis complete for %s: Score=%d, Issues=%d", path.name, score, len(issues))

        return AnalysisResult(
            file_name=path.name,
            file_path=str(path),
            functions=len(collector.functions),
            classes=len(collector.classes),
            imports=collector.imports,
            issues=issues,
            score=score,
            total_lines=len(source_code.splitlines()),
            has_main=self._has_main_guard(tree)
        )

    def _issue(self, issue_type: str, severity: str, line: int, element: str, message: str) -> Dict[str, Any]:
        """Build an issue record."""
        return {
            'type': issue_type,
            'severity': severity,
            'message': message,
            'line': line,
            'element': element
        }

    def _check_module(self, tree: ast.Module, issues: List[Dict[str, Any]]) -> None:
        """Check module-level documentation."""
        if ast.get_docstring(tree) is None:
            issues.append(self._issue('missing_module_docstring', 'low', 1, '<module>',
                                      "Module is missing a docstring."))

    def _check_class(self, node: ast.ClassDef, qualname: str, issues: List[Dict[str, Any]]) -> None:
        """Check class for a missing docstring."""
        if ast.get_docstring(node) is None:
            issues.append(self._issue('missing_docstring', 'high', node.lineno, qualname,
                                      f"Class '{qualname}' is missing a docstring."))

    def _check_function(self, node: DefinitionNode, qualname: str, is_method: bool,
                        issues: List[Dict[str, Any]]) -> None:
        """Check a function or method for documentation, type hints, size and risky defaults."""
        is_dunder = node.name.startswith('__') and node.name.endswith('__')
        if ast.get_docstring(node) is None and not is_dunder:
            issues.append(self._issue('missing_docstring', 'high', node.lineno, qualname,
                                      f"Function '{qualname}' is missing a docstring."))

        params = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
        if is_method and params and params[0].arg in ('self', 'cls'):
            params = params[1:]
        if node.args.vararg:
            params.append(node.args.vararg)
        if node.args.kwarg:
            params.append(node.args.kwarg)

        for arg in params:
            if arg.annotation is None:
                issues.append(self._issue('missing_param_hint', 'medium', node.lineno, qualname,
                                          f"Parameter '{arg.arg}' in function '{qualname}' is missing a type annotation."))

        if node.returns is None and node.name != '__init__':
            issues.append(self._issue('missing_return_hint', 'medium', node.lineno, qualname,
                                      f"Function '{qualname}' is missing a return type annotation."))

        if len(params) > MAX_ARGUMENTS:
            issues.append(self._issue('too_many_arguments', 'low', node.lineno, qualname,
                                      f"Function '{qualname}' takes {len(params)} parameters (limit {MAX_ARGUMENTS})."))

        length = (node.end_lineno or node.lineno) - node.lineno + 1
        if length > MAX_FUNCTION_LINES:
            issues.append(self._issue('long_function', 'low', node.lineno, qualname,
                                      f"Function '{qualname}' is {length} lines long (limit {MAX_FUNCTION_LINES})."))

        defaults = node.args.defaults + [d for d in node.args.kw_defaults if d is not None]
        if any(self._is_mutable_default(default) for default in defaults):
            issues.append(self._issue('mutable_default', 'medium', node.lineno, qualname,
                                      f"Function '{qualname}' uses a mutable default argument; use None instead."))

    @staticmethod
    def _is_mutable_default(default: ast.expr) -> bool:
        """Return True for list/dict/set literals or list()/dict()/set() calls used as defaults."""
        if isinstance(default, (ast.List, ast.Dict, ast.Set)):
            return True
        return (isinstance(default, ast.Call) and isinstance(default.func, ast.Name)
                and default.func.id in ('list', 'dict', 'set'))

    @staticmethod
    def _has_main_guard(tree: ast.Module) -> bool:
        """Return True if the module has a top-level `if __name__ == ...` block."""
        for node in tree.body:
            if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                    and isinstance(node.test.left, ast.Name) and node.test.left.id == '__name__'):
                return True
        return False

    def analyze_multiple(self, file_paths: List[Union[str, Path]]) -> List[AnalysisResult]:
        """
        Analyze multiple Python files. Files that fail are recorded in ``self.failures`` and skipped.

        Args:
            file_paths: List of file paths to analyze

        Returns:
            List of AnalysisResult objects for the files that were analyzed
        """
        self.failures = []
        results = []
        for file_path in file_paths:
            try:
                results.append(self.analyze(file_path))
            except (OSError, SyntaxError, UnicodeDecodeError) as exc:
                self.failures.append((str(file_path), str(exc)))
                self.logger.error("Failed to analyze %s: %s", file_path, exc)
        return results
