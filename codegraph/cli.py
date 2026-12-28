"""Command-line interface for CodeGraph Analyzer.

Examples
--------
    python -m codegraph analyze .
    python -m codegraph analyze ./src --format html --output report.html
    python -m codegraph analyze . --format json --fail-on-cycles
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .analyzer import analyze_project
from .report import render

EXIT_OK = 0
EXIT_CYCLES_FOUND = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codegraph",
        description=(
            "Static analysis for Python projects: dependency graph, "
            "circular-import detection, complexity hotspots, and "
            "JSON / Markdown / HTML reports."
        ),
    )
    parser.add_argument("--version", action="version", version=f"codegraph {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser(
        "analyze", help="Analyze a Python file or directory."
    )
    analyze.add_argument("path", help="Path to a Python file or project directory.")
    analyze.add_argument(
        "--format",
        choices=["json", "markdown", "html"],
        default="markdown",
        help="Report format (default: markdown).",
    )
    analyze.add_argument(
        "--output",
        "-o",
        metavar="FILE",
        help="Write the report to FILE instead of stdout.",
    )
    analyze.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="Directory name to skip; repeat for multiple directories.",
    )
    analyze.add_argument(
        "--fail-on-cycles",
        action="store_true",
        help="Exit with status 1 if circular dependencies are found (useful in CI).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "analyze":
        try:
            result = analyze_project(args.path, excludes=set(args.exclude))
        except FileNotFoundError as error:
            print(f"error: {error}", file=sys.stderr)
            return EXIT_ERROR

        report = render(result, args.format)

        if args.output:
            output_path = Path(args.output)
            try:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_text(report, encoding="utf-8")
            except OSError as error:
                print(f"error: could not write report: {error}", file=sys.stderr)
                return EXIT_ERROR
            print(
                f"Analyzed {len(result.modules)} module(s); "
                f"health score {result.health_score}/100; "
                f"{len(result.cycles)} cycle(s). Report written to {output_path}",
                file=sys.stderr,
            )
        else:
            sys.stdout.write(report)

        if args.fail_on_cycles and result.cycles:
            print(
                f"error: {len(result.cycles)} circular dependency group(s) found.",
                file=sys.stderr,
            )
            return EXIT_CYCLES_FOUND
        return EXIT_OK

    parser.print_help()  # pragma: no cover - argparse enforces subcommands
    return EXIT_ERROR


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
