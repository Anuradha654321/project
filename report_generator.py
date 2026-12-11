import logging
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from models import AnalysisResult


class ReportGenerator:
    """Generates the plain-text code quality report."""

    def __init__(self, report_dir: str = "reports"):
        """
        Initialize report generator.

        Args:
            report_dir: Directory to save reports
        """
        self.report_dir = Path(report_dir)
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)

    def generate_text_report(self, results: List[AnalysisResult], filename: Optional[str] = None,
                             failures: Optional[List[Tuple[str, str]]] = None) -> str:
        """
        Generate a text-based quality report.

        Args:
            results: List of AnalysisResult objects
            filename: Optional custom filename
            failures: Optional (file path, error) pairs for files that could not be analyzed

        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"quality_report_{timestamp}.txt"

        report_path = self.report_dir / filename

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("CODE QUALITY ANALYSIS REPORT\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")

            # Summary statistics
            f.write("OVERALL SUMMARY\n")
            f.write("-" * 80 + "\n")
            total_files = len(results)
            total_functions = sum(r.functions for r in results)
            total_classes = sum(r.classes for r in results)
            total_issues = sum(len(r.issues) for r in results)
            avg_score = sum(r.score for r in results) / total_files if total_files > 0 else 0

            f.write(f"Total Files Analyzed: {total_files}\n")
            f.write(f"Total Functions: {total_functions}\n")
            f.write(f"Total Classes: {total_classes}\n")
            f.write(f"Total Issues Found: {total_issues}\n")
            f.write(f"Average Quality Score: {avg_score:.1f}/100\n\n")

            breakdown = Counter(issue.get('type', 'unknown') for r in results for issue in r.issues)
            f.write("ISSUES BY TYPE\n")
            f.write("-" * 80 + "\n")
            if breakdown:
                for issue_type, count in breakdown.most_common():
                    f.write(f"{issue_type:<28} {count}\n")
            else:
                f.write("No issues found.\n")
            f.write("\n")

            if failures:
                f.write(f"FILES NOT ANALYZED ({len(failures)})\n")
                f.write("-" * 80 + "\n")
                for path, error in failures:
                    f.write(f"{path}: {error}\n")
                f.write("\n")

            # Detailed per-file report
            f.write("DETAILED ANALYSIS BY FILE\n")
            f.write("=" * 80 + "\n\n")

            for result in results:
                f.write(f"File: {result.file_name}\n")
                f.write(f"Path: {result.file_path}\n")
                f.write(f"Lines of Code: {result.total_lines}\n")
                f.write(f"Functions: {result.functions}\n")
                f.write(f"Classes: {result.classes}\n")
                f.write(f"Imports: {result.imports}\n")
                f.write(f"Has Main Guard: {'Yes' if result.has_main else 'No'}\n")
                f.write(f"Quality Score: {result.score}/100\n")

                if result.issues:
                    f.write(f"\nIssues Found ({len(result.issues)}):\n")
                    for idx, issue in enumerate(result.issues, 1):
                        severity = issue.get('severity', 'unknown').upper()
                        message = issue.get('message', 'Unknown issue')
                        line = issue.get('line', 'N/A')
                        f.write(f"  {idx}. [{severity}] Line {line}: {message}\n")
                else:
                    f.write("\nNo issues found!\n")

                if result.improvements:
                    f.write("\nSuggested Improvements:\n")
                    for idx, improvement in enumerate(result.improvements, 1):
                        f.write(f"  {idx}. {improvement}\n")

                f.write("\n" + "-" * 80 + "\n\n")

        self.logger.info(f"Text report generated: {report_path}")
        return str(report_path)
