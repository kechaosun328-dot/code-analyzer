"""Tests for AST analysis, complexity estimation, and project scanning."""

import ast
import tempfile
import textwrap
import unittest
from pathlib import Path

from codegraph.analyzer import analyze_project, cyclomatic_complexity


def complexity_of(source: str) -> int:
    tree = ast.parse(textwrap.dedent(source))
    function = tree.body[0]
    assert isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
    return cyclomatic_complexity(function)


class TestComplexity(unittest.TestCase):
    def test_straight_line_code_is_one(self):
        self.assertEqual(complexity_of("def f():\n    return 1\n"), 1)

    def test_each_branch_adds_one(self):
        source = """
            def f(x):
                if x > 0:
                    return 1
                elif x < 0:
                    return -1
                return 0
        """
        # 1 base + if + elif (a nested If) = 3
        self.assertEqual(complexity_of(source), 3)

    def test_boolean_operators_and_loops(self):
        source = """
            def f(items, flag):
                total = 0
                for item in items:
                    if item and flag:
                        total += item
                return total
        """
        # 1 base + for + if + one extra boolean operand = 4
        self.assertEqual(complexity_of(source), 4)

    def test_nested_function_scored_separately(self):
        source = """
            def outer(x):
                def inner(y):
                    if y:
                        return 1
                    return 0
                return inner(x)
        """
        self.assertEqual(complexity_of(source), 1)


class TestAnalyzeProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.py").write_text(
            '"""Module A."""\n\nimport b\nimport json\n\n\n'
            'def run():\n    """Run it."""\n    return b.helper()\n'
        )
        (self.root / "b.py").write_text(
            "import a\n\n\n"
            "class Helper:\n"
            "    def method(self, x):\n"
            "        if x:\n"
            "            return 1\n"
            "        return 0\n\n\n"
            "def helper():\n    return 42\n"
        )
        (self.root / "clean.py").write_text(
            '"""Clean module."""\n\n\ndef add(x, y):\n    """Add two numbers."""\n    return x + y\n'
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_cycle_and_ignores_clean_module(self):
        result = analyze_project(self.root)
        self.assertEqual(result.cycles, [["a", "b"]])

    def test_internal_vs_external_dependencies(self):
        result = analyze_project(self.root)
        modules = {module.name: module for module in result.modules}
        self.assertEqual(modules["a"].internal_dependencies, ["b"])
        self.assertIn("json", modules["a"].external_dependencies)
        self.assertEqual(modules["clean"].internal_dependencies, [])

    def test_extracts_functions_and_classes(self):
        result = analyze_project(self.root)
        modules = {module.name: module for module in result.modules}
        self.assertEqual([cls.name for cls in modules["b"].classes], ["Helper"])
        qualified = {fn.qualified_name for fn in modules["b"].functions}
        self.assertIn("Helper.method", qualified)
        self.assertIn("helper", qualified)

    def test_health_score_penalises_cycles(self):
        result = analyze_project(self.root)
        self.assertLess(result.health_score, 100)
        self.assertGreaterEqual(result.health_score, 0)

    def test_syntax_error_is_reported_not_raised(self):
        (self.root / "broken.py").write_text("def broken(:\n")
        result = analyze_project(self.root)
        broken = next(m for m in result.modules if m.name == "broken")
        self.assertIsNotNone(broken.parse_error)

    def test_excluded_directory_is_skipped(self):
        vendor = self.root / "vendor"
        vendor.mkdir()
        (vendor / "lib.py").write_text("x = 1\n")
        result = analyze_project(self.root, excludes={"vendor"})
        self.assertNotIn("vendor.lib", {m.name for m in result.modules})

    def test_missing_path_raises(self):
        with self.assertRaises(FileNotFoundError):
            analyze_project(self.root / "does-not-exist")


if __name__ == "__main__":
    unittest.main()
