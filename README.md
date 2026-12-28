# CodeGraph Analyzer 🔍

> **中文简介**：一个零依赖的 Python 静态分析工具。指向任意 Python 项目，它会构建模块依赖图、用 Tarjan 强连通分量算法检测循环导入、用 PageRank 找出结构上最重要的模块、估算圈复杂度热点，并生成 HTML / Markdown / JSON 报告——只用标准库，基于 AST 解析，绝不执行被分析的代码。用法：`python -m codegraph <项目路径>`，详见下方英文文档。

## CodeGraph Analyzer

A **dependency-free** static analysis tool for Python projects. Point it at a
codebase and it builds the module dependency graph, detects circular imports,
ranks modules by structural importance, finds complexity hotspots, and
generates a report in **HTML, Markdown, or JSON** — using nothing but the
Python standard library.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

## Why?

Circular imports cause some of Python's most confusing runtime errors, and
"which module is everything depending on?" is hard to answer by reading code.
CodeGraph answers both questions automatically by parsing your code's
**abstract syntax tree (AST)** — it never executes the code it analyzes, so
it's safe to run on any project.

## Features

- 🕸️ **Dependency graph** — maps every internal `import` between modules
- 🔄 **Circular dependency detection** — Tarjan's strongly-connected-components
  algorithm, implemented iteratively in O(V + E)
- ⭐ **PageRank centrality** — finds the modules the rest of the codebase
  structurally depends on most
- 🌡️ **Cyclomatic complexity** — per-function estimates that surface
  refactoring hotspots
- 📊 **Health score (0–100)** — a transparent heuristic combining cycles,
  complexity, module size, docstring coverage, and parse errors
- 📄 **Three report formats** — a self-contained HTML dashboard with an SVG
  dependency graph, Markdown for pull requests, JSON for tooling/CI
- 🚦 **CI-friendly** — `--fail-on-cycles` exits non-zero when cycles exist
- 🪶 **Zero dependencies** — pure standard library, Python 3.10+

## Quick start

No installation needed — clone and run:

```bash
git clone https://github.com/<your-username>/codegraph-analyzer.git
cd codegraph-analyzer

# Analyze the included sample project (it has an intentional circular import)
python -m codegraph analyze examples/sample_project
```

Generate the HTML dashboard and open it in your browser:

```bash
python -m codegraph analyze examples/sample_project --format html --output report.html
```

Analyze your own project:

```bash
python -m codegraph analyze path/to/your/project --format markdown --output report.md
python -m codegraph analyze . --format json > report.json
```

Optionally install it as a `codegraph` command:

```bash
pip install .
codegraph analyze . --format html --output report.html
```

## Example output

Running against `examples/sample_project` finds the deliberately planted
circular dependency between `inventory` and `orders`:

```text
Health score: 90/100
Modules: 4 · Lines of code: 74 · Functions: 9 · Classes: 1
Dependency cycles: 1
  inventory → orders → inventory
Most central module: orders (PageRank 1.0000)
Complexity hotspot: pricing.apply_discount (complexity 9)
```

A pre-generated dashboard is committed at
[`examples/sample-report.html`](examples/sample-report.html) — download it and
open it in any browser.

## CLI reference

```text
python -m codegraph analyze PATH [options]

  --format {json,markdown,html}   Report format (default: markdown)
  --output FILE, -o FILE          Write to FILE instead of stdout
  --exclude DIR                   Skip a directory name (repeatable)
  --fail-on-cycles                Exit 1 if circular dependencies are found
```

Directories like `.git`, `.venv`, `__pycache__`, `build`, and `dist` are
skipped automatically.

Use it in CI to stop new circular imports from landing:

```yaml
- name: Check for circular dependencies
  run: python -m codegraph analyze src --format json --fail-on-cycles > report.json
```

## How it works

```text
source files ──► analyzer.py ──► models.py ──► graph.py ──► report.py
                 (AST parsing)    (dataclasses)  (Tarjan SCC,   (JSON /
                                                  PageRank)      Markdown /
                                                                 HTML+SVG)
```

| Module | Responsibility |
| --- | --- |
| `codegraph/analyzer.py` | Discovers `.py` files, parses each with `ast`, extracts imports, functions, classes, docstrings, and complexity |
| `codegraph/graph.py` | Tarjan's SCC algorithm for cycle detection; PageRank for module centrality |
| `codegraph/models.py` | Typed dataclasses (`ModuleInfo`, `FunctionInfo`, `AnalysisResult`) and the health-score heuristic |
| `codegraph/report.py` | Renders the same result as JSON, Markdown, or a self-contained HTML dashboard with an SVG graph |
| `codegraph/cli.py` | `argparse` command-line interface and exit codes |

## Concepts demonstrated

- **Compilers / parsing** — working with abstract syntax trees via `ast`
- **Graph algorithms** — strongly connected components (Tarjan), PageRank,
  directed graphs, iterative DFS to avoid recursion limits
- **Software metrics** — cyclomatic complexity, coupling, docstring coverage
- **Clean architecture** — separation of analysis, domain models, and reporting
- **Testing** — 28 unit tests with `unittest`, including temp-project fixtures
- **CI/CD** — GitHub Actions matrix across Python 3.10–3.12

New to the codebase? [`LEARNING.md`](LEARNING.md) is a study guide that
explains every algorithm used here and how to talk about the project.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

## Roadmap

- [ ] Support analyzing JavaScript/TypeScript import graphs
- [ ] Incremental analysis with a file-hash cache for large repos
- [ ] Config file (`codegraph.toml`) for excludes and thresholds
- [ ] `--watch` mode that regenerates the HTML report on change
- [ ] Coupling metrics (afferent/efferent) and instability index per module
- [ ] Publish to PyPI

## Limitations

- Import resolution is heuristic: dynamic imports (`importlib.import_module`)
  and imports inside strings are not tracked.
- Complexity is an estimate based on decision points, not a full
  control-flow graph.
- The health score is a documented heuristic, not an objective measure.

## License

[MIT](LICENSE)
