"""Static analysis of Python source code using the standard-library AST."""

from __future__ import annotations

import ast
from pathlib import Path

from .graph import find_cycles, pagerank
from .models import AnalysisResult, ClassInfo, FunctionInfo, ModuleInfo

DEFAULT_EXCLUDES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
}

_BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.IfExp,
    ast.ExceptHandler,
    ast.With,
    ast.AsyncWith,
    ast.Assert,
)


def cyclomatic_complexity(node: ast.AST) -> int:
    """Estimate cyclomatic complexity for one function body.

    Complexity starts at 1 and increases for each decision point. Boolean
    operators add one path per extra operand, and comprehension ``if``
    clauses are counted too. Nested functions are scored separately, so
    their branches are not double-counted in the outer function.
    """
    score = 1
    stack = list(ast.iter_child_nodes(node))
    while stack:
        current = stack.pop()
        if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(current, _BRANCH_NODES):
            score += 1
        elif isinstance(current, ast.BoolOp):
            score += max(0, len(current.values) - 1)
        elif isinstance(current, ast.comprehension):
            score += len(current.ifs)
        elif isinstance(current, ast.Match):
            score += max(0, len(current.cases) - 1)
        stack.extend(ast.iter_child_nodes(current))
    return score


def _module_name(path: Path, root: Path) -> str:
    relative = path.relative_to(root).with_suffix("")
    parts = list(relative.parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts) or root.name


def _count_loc(source: str) -> int:
    return sum(
        1
        for line in source.splitlines()
        if line.strip() and not line.strip().startswith("#")
    )


def _resolve_relative_import(module: str, level: int, imported: str | None) -> str:
    package_parts = module.split(".")[:-1] if "." in module else []
    if level > 1:
        package_parts = package_parts[: -(level - 1)] if level - 1 <= len(package_parts) else []
    parts = package_parts + ([imported] if imported else [])
    return ".".join(parts)


def _extract_imports(tree: ast.Module, module_name: str) -> list[str]:
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = _resolve_relative_import(module_name, node.level, node.module)
            else:
                base = node.module or ""
            if base:
                imports.add(base)
            # `from package import submodule` may be an internal edge too.
            for alias in node.names:
                if alias.name != "*":
                    imports.add(f"{base}.{alias.name}" if base else alias.name)
    return sorted(imports)


def _qualified(prefix: str, name: str) -> str:
    return f"{prefix}.{name}" if prefix else name


def _extract_symbols(tree: ast.Module) -> tuple[list[FunctionInfo], list[ClassInfo]]:
    functions: list[FunctionInfo] = []
    classes: list[ClassInfo] = []

    def visit(node: ast.AST, prefix: str = "") -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualified = _qualified(prefix, child.name)
                functions.append(
                    FunctionInfo(
                        name=child.name,
                        qualified_name=qualified,
                        line=child.lineno,
                        end_line=child.end_lineno or child.lineno,
                        complexity=cyclomatic_complexity(child),
                        argument_count=len(child.args.posonlyargs)
                        + len(child.args.args)
                        + len(child.args.kwonlyargs)
                        + bool(child.args.vararg)
                        + bool(child.args.kwarg),
                        is_async=isinstance(child, ast.AsyncFunctionDef),
                        has_docstring=ast.get_docstring(child) is not None,
                    )
                )
                visit(child, qualified)
            elif isinstance(child, ast.ClassDef):
                qualified = _qualified(prefix, child.name)
                methods = [
                    item
                    for item in child.body
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                ]
                classes.append(
                    ClassInfo(
                        name=child.name,
                        line=child.lineno,
                        bases=[ast.unparse(base) for base in child.bases],
                        method_count=len(methods),
                        has_docstring=ast.get_docstring(child) is not None,
                    )
                )
                visit(child, qualified)
            else:
                visit(child, prefix)

    visit(tree)
    return functions, classes


def discover_python_files(root: Path, excludes: set[str] | None = None) -> list[Path]:
    excluded = DEFAULT_EXCLUDES | (excludes or set())
    if root.is_file():
        return [root] if root.suffix == ".py" else []
    return sorted(
        path
        for path in root.rglob("*.py")
        if not any(part in excluded for part in path.relative_to(root).parts)
    )


def analyze_project(path: str | Path, excludes: set[str] | None = None) -> AnalysisResult:
    """Analyze a Python file or directory and return a complete result."""
    root = Path(path).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path does not exist: {root}")

    scan_root = root if root.is_dir() else root.parent
    files = discover_python_files(root, excludes)
    modules: list[ModuleInfo] = []

    for file_path in files:
        name = _module_name(file_path, scan_root)
        relative_path = str(file_path.relative_to(scan_root))
        try:
            source = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            source = file_path.read_text(encoding="utf-8", errors="replace")

        module = ModuleInfo(
            name=name,
            path=relative_path,
            lines_of_code=_count_loc(source),
        )
        try:
            tree = ast.parse(source, filename=str(file_path))
        except SyntaxError as error:
            module.parse_error = f"Line {error.lineno}: {error.msg}"
            modules.append(module)
            continue

        module.imports = _extract_imports(tree, name)
        module.functions, module.classes = _extract_symbols(tree)
        module.has_docstring = ast.get_docstring(tree) is not None
        modules.append(module)

    known_modules = {module.name for module in modules}
    # Also allow `import utils` to match `app.utils` when scanning a repo root.
    short_names: dict[str, str] = {}
    for module in modules:
        short_names.setdefault(module.name.rsplit(".", 1)[-1], module.name)

    for module in modules:
        internal: set[str] = set()
        external: set[str] = set()
        for imported in module.imports:
            match = _match_internal(imported, known_modules, short_names)
            if match:
                if match != module.name:
                    internal.add(match)
            else:
                external.add(imported.split(".")[0])
        module.internal_dependencies = sorted(internal)
        module.external_dependencies = sorted(external)

    graph = {module.name: module.internal_dependencies for module in modules}
    return AnalysisResult(
        root=str(root),
        modules=sorted(modules, key=lambda item: item.name),
        cycles=find_cycles(graph),
        centrality=pagerank(graph),
    )


def _match_internal(
    imported: str, known_modules: set[str], short_names: dict[str, str]
) -> str | None:
    candidate = imported
    while candidate:
        if candidate in known_modules:
            return candidate
        candidate = candidate.rpartition(".")[0]
    return short_names.get(imported.split(".")[0])
