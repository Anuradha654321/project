"""Command-line entry point: scan Python files, report code quality, suggest improvements and generate tests."""
import argparse
import logging
import sys
from pathlib import Path
from typing import List, Optional

from analyzer import CodeAnalyzer
from assistant import ImprovementAssistant
from logger_setup import setup_logging
from report_generator import ReportGenerator
from scanner import FileScanner

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(description="Scan Python files for code quality and documentation gaps.")
    parser.add_argument("paths", nargs="+", help="Python files and/or folders to scan")
    parser.add_argument("--output", default="reports",
                        help="Directory for reports and generated tests (default: reports)")
    parser.add_argument("--log", default="logs/app.log", help="Log file path (default: logs/app.log)")
    parser.add_argument("--no-tests", action="store_true", help="Skip generating contract tests")
    return parser


def run(paths: List[str], output_dir: str, log_file: str, generate_tests: bool = True) -> int:
    """
    Run the full pipeline: scan, analyze, suggest improvements, generate tests and write reports.

    Returns:
        Process exit code: 0 on success, 1 when no Python files were found
    """
    setup_logging(log_file)
    files = FileScanner().collect(paths)
    if not files:
        logger.error("No Python files found in: %s", ", ".join(paths))
        print("No Python files found.", file=sys.stderr)
        return 1
    logger.info("Scanning %d Python file(s)", len(files))

    analyzer = CodeAnalyzer()
    results = analyzer.analyze_multiple(files)

    assistant = ImprovementAssistant()
    out_dir = Path(output_dir)
    for result in results:
        result.improvements = assistant.suggest_improvements(result)
        if generate_tests:
            result.generated_tests = str(assistant.write_test_module(result.file_path, out_dir / "generated_tests"))

    reporter = ReportGenerator(str(out_dir))
    text_path = reporter.generate_text_report(results, "quality_report.txt", failures=analyzer.failures)

    print(f"Analyzed {len(results)} file(s); {len(analyzer.failures)} failed.")
    for result in results:
        print(f"  {result.summary()}")
    print(f"Text report:  {text_path}")
    for result in results:
        if result.generated_tests:
            print(f"Generated tests: {result.generated_tests}")
    print(f"Log file:     {Path(log_file).resolve()}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """Parse command-line arguments and run the pipeline."""
    args = build_parser().parse_args(argv)
    return run(args.paths, args.output, args.log, generate_tests=not args.no_tests)


if __name__ == "__main__":
    sys.exit(main())
