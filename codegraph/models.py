"""Data models shared by the analyzer, graph engine, and reporters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class FunctionInfo:
    name: str
    qualified_name: str
    line: int
    end_line: int
    complexity: int
    argument_count: int
    is_async: bool = False
    has_docstring: bool = False

    @property
    def length(self) -> int:
        return max(1, self.end_line - self.line + 1)


@dataclass(slots=True)
class ClassInfo:
    name: str
    line: int
    bases: list[str] = field(default_factory=list)
    method_count: int = 0
    has_docstring: bool = False


@dataclass(slots=True)
class ModuleInfo:
    name: str
    path: str
    lines_of_code: int
    imports: list[str] = field(default_factory=list)
    internal_dependencies: list[str] = field(default_factory=list)
    external_dependencies: list[str] = field(default_factory=list)
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    has_docstring: bool = False
    parse_error: str | None = None

    @property
    def total_complexity(self) -> int:
        return sum(function.complexity for function in self.functions)

    @property
    def max_complexity(self) -> int:
        return max((function.complexity for function in self.functions), default=0)

    @property
    def documented_symbols(self) -> int:
        documented = int(self.has_docstring)
        documented += sum(function.has_docstring for function in self.functions)
        documented += sum(cls.has_docstring for cls in self.classes)
        return documented

    @property
    def total_symbols(self) -> int:
        return 1 + len(self.functions) + len(self.classes)

    @property
    def docstring_coverage(self) -> float:
        return round(100 * self.documented_symbols / self.total_symbols, 1)

    def to_dict(self) -> dict:
        data = asdict(self)
        data.update(
            total_complexity=self.total_complexity,
            max_complexity=self.max_complexity,
            docstring_coverage=self.docstring_coverage,
        )
        return data


@dataclass(slots=True)
class AnalysisResult:
    root: str
    modules: list[ModuleInfo]
    cycles: list[list[str]]
    centrality: dict[str, float]

    @property
    def total_loc(self) -> int:
        return sum(module.lines_of_code for module in self.modules)

    @property
    def total_functions(self) -> int:
        return sum(len(module.functions) for module in self.modules)

    @property
    def total_classes(self) -> int:
        return sum(len(module.classes) for module in self.modules)

    @property
    def edge_count(self) -> int:
        return sum(len(module.internal_dependencies) for module in self.modules)

    @property
    def health_score(self) -> int:
        """A transparent 0-100 heuristic, not a claim of objective quality.

        Penalties: dependency cycles, very complex functions, oversized
        modules, missing docstrings, and unparseable files.
        """
        if not self.modules:
            return 0
        score = 100.0
        score -= min(30, 10 * len(self.cycles))
        complex_functions = sum(
            1
            for module in self.modules
            for function in module.functions
            if function.complexity > 10
        )
        score -= min(25, 3 * complex_functions)
        score -= min(15, 3 * sum(module.lines_of_code > 500 for module in self.modules))
        average_coverage = sum(m.docstring_coverage for m in self.modules) / len(self.modules)
        score -= max(0.0, (70 - average_coverage) * 0.25)
        score -= min(20, 10 * sum(module.parse_error is not None for module in self.modules))
        return max(0, min(100, round(score)))

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "summary": {
                "modules": len(self.modules),
                "lines_of_code": self.total_loc,
                "functions": self.total_functions,
                "classes": self.total_classes,
                "internal_edges": self.edge_count,
                "cycles": len(self.cycles),
                "health_score": self.health_score,
            },
            "cycles": self.cycles,
            "centrality": self.centrality,
            "modules": [module.to_dict() for module in self.modules],
        }
