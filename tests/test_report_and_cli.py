"""Tests for the three report formats and the command-line interface."""

import json
import tempfile
import unittest
from pathlib import Path

from codegraph.analyzer import analyze_project
from codegraph.cli import EXIT_CYCLES_FOUND, EXIT_ERROR, EXIT_OK, main
from codegraph.report import render, render_html, render_json, render_markdown


class ReportTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.py").write_text("import b\n\n\ndef run():\n    return b.go()\n")
        (self.root / "b.py").write_text("import a\n\n\ndef go():\n    return 1\n")
        self.result = analyze_project(self.root)

    def tearDown(self):
        self.tmp.cleanup()


class TestReports(ReportTestCase):
    def test_json_report_is_valid_and_complete(self):
        data = json.loads(render_json(self.result))
        self.assertEqual(data["summary"]["modules"], 2)
        self.assertEqual(data["cycles"], [["a", "b"]])
        self.assertIn("health_score", data["summary"])

    def test_markdown_report_mentions_cycle(self):
        report = render_markdown(self.result)
        self.assertIn("# CodeGraph Analysis Report", report)
        self.assertIn("`a`", report)
        self.assertIn("Health score", report)

    def test_html_report_is_self_contained_dashboard(self):
        report = render_html(self.result)
        self.assertIn("<!DOCTYPE html>", report)
        self.assertIn("<svg", report)  # dependency graph
        self.assertIn("Dependency graph", report)
        self.assertNotIn("http://", report)  # no external assets
        self.assertNotIn("https://", report)

    def test_render_dispatch_and_unknown_format(self):
        self.assertEqual(render(self.result, "json"), render_json(self.result))
        with self.assertRaises(ValueError):
            render(self.result, "pdf")


class TestCli(ReportTestCase):
    def test_analyze_writes_report_file(self):
        output = self.root / "report.html"
        exit_code = main(
            ["analyze", str(self.root), "--format", "html", "--output", str(output)]
        )
        self.assertEqual(exit_code, EXIT_OK)
        self.assertIn("<svg", output.read_text(encoding="utf-8"))

    def test_fail_on_cycles_exit_code(self):
        exit_code = main(
            ["analyze", str(self.root), "--format", "json", "--fail-on-cycles"]
        )
        self.assertEqual(exit_code, EXIT_CYCLES_FOUND)

    def test_missing_path_exit_code(self):
        exit_code = main(["analyze", str(self.root / "nope")])
        self.assertEqual(exit_code, EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
