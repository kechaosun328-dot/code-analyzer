"""CodeGraph Analyzer — dependency-free static analysis for Python projects."""

from .analyzer import analyze_project, cyclomatic_complexity
from .graph import find_cycles, pagerank, strongly_connected_components
from .models import AnalysisResult, ClassInfo, FunctionInfo, ModuleInfo
from .report import render, render_html, render_json, render_markdown

__version__ = "1.0.0"

__all__ = [
    "AnalysisResult",
    "ClassInfo",
    "FunctionInfo",
    "ModuleInfo",
    "__version__",
    "analyze_project",
    "cyclomatic_complexity",
    "find_cycles",
    "pagerank",
    "render",
    "render_html",
    "render_json",
    "render_markdown",
    "strongly_connected_components",
]
