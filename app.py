"""Streamlit dashboard for the Python code quality analyzer."""
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence, Tuple

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analyzer import CodeAnalyzer
from assistant import ImprovementAssistant
from logger_setup import setup_logging
from models import AnalysisResult
from report_generator import ReportGenerator
from scanner import FileScanner

ROOT = Path(__file__).resolve().parent
SAMPLE_DIR = ROOT / "sample_files"
LOG_FILE = ROOT / "logs" / "app.log"

SAMPLE_SOURCE = "Sample files"
UPLOAD_SOURCE = "Upload my files"
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
SEVERITY_COLOURS = {"high": "#DC2626", "medium": "#D97706", "low": "#2563EB"}

CSS = """
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 3rem;}
.hero {padding: 1.4rem 1.6rem; border-radius: 16px; margin-bottom: 1.25rem;
       background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF;}
.hero h1 {font-size: 1.9rem; margin: 0 0 .35rem 0; color: #FFFFFF;}
.hero p {margin: 0; opacity: .92; font-size: 1rem;}
.step-card {border: 1px solid #E2E8F0; border-radius: 14px; padding: 1.1rem 1.2rem; height: 100%;}
.step-card .num {display: inline-block; width: 30px; height: 30px; border-radius: 50%; text-align: center;
                 line-height: 30px; font-weight: 700; background: #DBEAFE; color: #1D4ED8; margin-bottom: .5rem;}
.step-card h4 {margin: 0 0 .3rem 0;}
.step-card p {margin: 0; color: #475569; font-size: .92rem;}
</style>
"""


@dataclass
class Bundle:
    """Everything the dashboard shows for one analysis run."""

    source_label: str
    results: List[AnalysisResult]
    failures: List[Tuple[str, str]]
    report_text: str

    @property
    def average_score(self) -> float:
        return sum(r.score for r in self.results) / len(self.results) if self.results else 0.0

    @property
    def total_issues(self) -> int:
        return sum(len(r.issues) for r in self.results)


@st.cache_resource
def init_logging() -> None:
    """Attach the application log file once per server process."""
    setup_logging(str(LOG_FILE))


def score_colour(score: float) -> str:
    if score >= 80:
        return "#16A34A"
    if score >= 60:
        return "#D97706"
    return "#DC2626"


def score_gauge(score: float, title: str, height: int = 230) -> go.Figure:
    """Build a Plotly gauge for a 0-100 quality score."""
    figure = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"font": {"size": 38}},
        title={"text": title, "font": {"size": 15}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#94A3B8"},
            "bar": {"color": score_colour(score), "thickness": 0.3},
            "bgcolor": "#F1F5F9",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 60], "color": "#FEE2E2"},
                {"range": [60, 80], "color": "#FEF3C7"},
                {"range": [80, 100], "color": "#DCFCE7"},
            ],
        },
    ))
    figure.update_layout(height=height, margin=dict(l=24, r=24, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)")
    return figure


def analyze_paths(paths: Sequence[str], source_label: str, hide_folders: bool = False) -> Bundle:
    """Analyze files, add suggestions and render the text report in memory."""
    analyzer = CodeAnalyzer()
    results = analyzer.analyze_multiple(list(paths))
    assistant = ImprovementAssistant()
    for result in results:
        result.improvements = assistant.suggest_improvements(result)

    failures = list(analyzer.failures)
    if hide_folders:
        for result in results:
            result.file_path = result.file_name
        failures = [(Path(path).name, error) for path, error in failures]

    with tempfile.TemporaryDirectory(prefix="cqa_report_") as report_dir:
        report_path = ReportGenerator(report_dir).generate_text_report(
            results, "quality_report.txt", failures=failures)
        report_text = Path(report_path).read_text(encoding="utf-8")
    return Bundle(source_label, results, failures, report_text)


def run_analysis(source: str, uploads: list) -> Bundle:
    """Analyze either the bundled samples or the uploaded files."""
    if source == SAMPLE_SOURCE:
        return analyze_paths(FileScanner().collect([str(SAMPLE_DIR)]), source)

    with tempfile.TemporaryDirectory(prefix="cqa_uploads_") as upload_root:
        paths = []
        for index, upload in enumerate(uploads):
            folder = Path(upload_root) / str(index)
            folder.mkdir()
            target = folder / Path(upload.name).name
            target.write_bytes(upload.getvalue())
            paths.append(str(target))
        return analyze_paths(paths, source, hide_folders=True)


def render_hero() -> None:
    st.markdown(
        '<div class="hero"><h1>Python Code Quality Analyzer</h1>'
        "<p>Find missing docstrings, type hints and simple quality issues, then download a text report.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_empty_state() -> None:
    steps = [
        ("1", "Choose a source", "Analyze the bundled sample files or upload your own .py files."),
        ("2", "Run the analysis", "Click Run analysis. Files are scanned in memory and nothing is saved for you."),
        ("3", "Review and download", "Check gauges, issues and suggestions, then download the text report."),
    ]
    columns = st.columns(3)
    for column, (number, title, text) in zip(columns, steps):
        with column:
            st.markdown(
                f'<div class="step-card"><span class="num">{number}</span>'
                f"<h4>{title}</h4><p>{text}</p></div>",
                unsafe_allow_html=True,
            )


def render_summary(bundle: Bundle) -> None:
    gauge_col, *metric_cols = st.columns([1.6, 1, 1, 1, 1])
    with gauge_col:
        st.plotly_chart(score_gauge(bundle.average_score, "Average quality", height=210),
                        width="stretch", config={"displayModeBar": False})
    metrics = [
        ("Files", len(bundle.results)),
        ("Functions", sum(r.functions for r in bundle.results)),
        ("Classes", sum(r.classes for r in bundle.results)),
        ("Issues", bundle.total_issues),
    ]
    for column, (label, value) in zip(metric_cols, metrics):
        column.metric(label, value)


def render_overview(bundle: Bundle) -> None:
    for start in range(0, len(bundle.results), 3):
        row = bundle.results[start:start + 3]
        for column, result in zip(st.columns(3), row):
            with column:
                st.plotly_chart(score_gauge(result.score, result.file_name),
                                width="stretch", config={"displayModeBar": False})
                st.caption(f"{result.functions} functions · {result.classes} classes · "
                           f"{len(result.issues)} issues")

    st.subheader("Issues by type")
    counts = Counter(issue["type"] for r in bundle.results for issue in r.issues)
    if not counts:
        st.success("No issues found in the analyzed files.")
        return
    types, values = zip(*counts.most_common())
    figure = go.Figure(go.Bar(x=list(values), y=list(types), orientation="h", marker_color="#2563EB"))
    figure.update_layout(height=max(220, 40 * len(types)), margin=dict(l=10, r=10, t=10, b=10),
                         yaxis=dict(autorange="reversed"), xaxis=dict(title="Count"),
                         paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})


def render_issues(bundle: Bundle) -> None:
    rows = [
        {"File": r.file_name, "Line": issue.get("line"), "Severity": issue["severity"],
         "Type": issue["type"], "Message": issue["message"]}
        for r in bundle.results for issue in r.issues
    ]
    if not rows:
        st.success("No issues found in the analyzed files.")
        return

    df = pd.DataFrame(rows)
    severity_col, file_col = st.columns(2)
    severities = severity_col.multiselect("Severity", list(SEVERITY_ORDER), default=list(SEVERITY_ORDER))
    files = file_col.multiselect("File", sorted(df["File"].unique()), default=sorted(df["File"].unique()))
    filtered = df[df["Severity"].isin(severities) & df["File"].isin(files)].copy()
    filtered["_rank"] = filtered["Severity"].map(SEVERITY_ORDER)
    filtered = filtered.sort_values(["_rank", "File", "Line"]).drop(columns="_rank")

    st.caption(f"Showing {len(filtered)} of {len(df)} issues")
    st.dataframe(filtered, width="stretch", hide_index=True, height=min(480, 36 * (len(filtered) + 1) + 4))


def render_suggestions(bundle: Bundle) -> None:
    for result in sorted(bundle.results, key=lambda r: r.score):
        with st.expander(f"{result.file_name} · {result.score}/100", expanded=result.score < 60):
            if not result.improvements:
                st.success("No suggestions. This file meets every rule.")
                continue
            for suggestion in result.improvements:
                if suggestion.startswith("Priority:"):
                    st.warning(suggestion)
                else:
                    st.markdown(f"- {suggestion}")


def render_files(bundle: Bundle) -> None:
    df = pd.DataFrame([
        {"File": r.file_name, "Score": r.score, "Lines": r.total_lines, "Functions": r.functions,
         "Classes": r.classes, "Imports": r.imports, "Issues": len(r.issues),
         "Main guard": "Yes" if r.has_main else "No"}
        for r in bundle.results
    ])
    st.dataframe(
        df,
        width="stretch",
        hide_index=True,
        column_config={"Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d")},
    )
    if bundle.failures:
        st.subheader(f"Files not analyzed ({len(bundle.failures)})")
        failed = pd.DataFrame(bundle.failures, columns=["File", "Error"])
        st.dataframe(failed, width="stretch", hide_index=True)


def render_report(bundle: Bundle) -> None:
    st.code(bundle.report_text, language="text")


def render_results(bundle: Bundle) -> None:
    if bundle.failures:
        st.warning(f"{len(bundle.failures)} file(s) could not be analyzed. See the Files tab.")

    left, right = st.columns([3, 1])
    left.caption(f"Source: {bundle.source_label} · {len(bundle.results)} file(s) analyzed")
    right.download_button(
        "Download text report",
        data=bundle.report_text,
        file_name="quality_report.txt",
        mime="text/plain",
        width="stretch",
        type="primary",
    )

    render_summary(bundle)
    overview, issues, suggestions, files, report = st.tabs(
        ["Overview", "Issues", "Suggestions", "Files", "Report preview"])
    with overview:
        render_overview(bundle)
    with issues:
        render_issues(bundle)
    with suggestions:
        render_suggestions(bundle)
    with files:
        render_files(bundle)
    with report:
        render_report(bundle)


def render_sidebar() -> None:
    with st.sidebar:
        st.header("Analyze code")
        source = st.radio("Source", [SAMPLE_SOURCE, UPLOAD_SOURCE], key="source")
        uploads = []
        if source == UPLOAD_SOURCE:
            uploads = st.file_uploader("Python files", type=["py"], accept_multiple_files=True, key="uploads") or []
        else:
            sample_count = len(list(SAMPLE_DIR.glob("*.py")))
            st.caption(f"{sample_count} sample file(s) from sample_files/")

        if st.button("Run analysis", type="primary", width="stretch",
                     disabled=source == UPLOAD_SOURCE and not uploads):
            with st.spinner("Analyzing files..."):
                bundle = run_analysis(source, uploads)
            if bundle.results:
                st.session_state["bundle"] = bundle
            else:
                st.session_state.pop("bundle", None)
                st.error("No Python files were found to analyze.")

        with st.expander("How the score works"):
            st.markdown(
                "Each file starts at **100**. Issues subtract points:\n\n"
                "| Severity | Penalty | Examples |\n"
                "|---|---|---|\n"
                "| High | -5 | Missing function or class docstring |\n"
                "| Medium | -3 | Missing type hint, bare `except`, mutable default |\n"
                "| Low | -1 | Missing module docstring, long or wide function |\n\n"
                "Colours: green 80+, amber 60-79, red below 60."
            )


def main() -> None:
    st.set_page_config(page_title="Code Quality Analyzer", page_icon="🔍", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    init_logging()
    render_sidebar()
    render_hero()

    bundle = st.session_state.get("bundle")
    if bundle is None:
        render_empty_state()
    else:
        render_results(bundle)


main()
