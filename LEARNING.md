# Learning Guide — Understanding CodeGraph Analyzer

This guide explains how the project works so you can explain it in class,
in an interview, or in your own words on GitHub. Read it, run the commands,
break things, and make the project yours.

## The 30-second explanation

> "CodeGraph Analyzer is a static analysis tool for Python. It parses each
> file into an abstract syntax tree, extracts the imports to build a directed
> dependency graph between modules, then runs graph algorithms on it —
> Tarjan's algorithm to find circular dependencies and PageRank to find the
> most central modules. It also estimates cyclomatic complexity per function
> and generates HTML, Markdown, or JSON reports. It uses only the standard
> library."

## Key concepts

### 1. Static analysis and the AST

*Static analysis* means examining code without running it. Python's `ast`
module parses source text into an **abstract syntax tree**: a tree where each
node is a construct like `FunctionDef`, `Import`, or `If`.

Try it yourself:

```bash
python3 -c "import ast; print(ast.dump(ast.parse('import os\nx = 1 + 2'), indent=2))"
```

In this project, `codegraph/analyzer.py` walks that tree to collect imports,
functions, classes, and docstrings. Because the analyzed code is never
executed, the tool is safe to run on untrusted or broken projects — a file
with a syntax error is reported, not crashed on.

### 2. The dependency graph

Each module is a **node**. If module A imports module B, there is a directed
**edge** A → B. Almost every question about codebase structure becomes a
graph question:

- "Are there circular imports?" → "Does the graph contain a cycle?"
- "Which module does everything depend on?" → "Which node is most central?"

### 3. Tarjan's algorithm (cycle detection)

A **strongly connected component (SCC)** is a maximal set of nodes where
every node can reach every other node. In a dependency graph, an SCC with
more than one module *is* a circular dependency.

Tarjan's algorithm finds all SCCs in a single depth-first search, in
**O(V + E)** time. It tracks for each node:

- `index` — when the node was first visited
- `lowlink` — the smallest index reachable from the node

When `lowlink[node] == index[node]`, the node is the root of an SCC, and
everything above it on the stack forms one component.

The implementation in `codegraph/graph.py` is **iterative** (explicit work
stack instead of recursion) so a chain of 5,000 imports won't hit Python's
recursion limit — there's a test proving exactly that.

### 4. PageRank (module centrality)

PageRank was invented to rank web pages; here it ranks modules. A module is
important if many modules import it — especially if those modules are
themselves important. The score is computed by iterating

```text
rank(m) = (1 - d)/N + d * Σ rank(importer) / out_degree(importer)
```

with damping factor `d = 0.85` until the scores converge. Scores are
normalized so the most central module is 1.0.

### 5. Cyclomatic complexity

Cyclomatic complexity estimates the number of independent paths through a
function: start at 1, add 1 for each decision point (`if`, `for`, `while`,
`except`, ternary, boolean operator, comprehension filter, …). High values
(roughly > 10) suggest a function is doing too much and is hard to test —
you'd need at least that many test cases to cover every path.

Nested functions are scored separately so their branches aren't
double-counted in the outer function.

### 6. The health score

The 0–100 score in `codegraph/models.py` is a **heuristic**: it subtracts
points for cycles, very complex functions, oversized modules, low docstring
coverage, and unparseable files. Being able to say "it's a transparent
heuristic with documented penalties, not an objective truth" is exactly the
kind of honest engineering judgment interviewers like.

## Likely questions (with answers)

**Why not just use regex to find imports?**
Regex can't distinguish `import os` in code from the same text in a string
or comment, and it breaks on multi-line imports. The AST is the actual
structure the interpreter sees, so it's correct by construction.

**What's the time complexity of the whole analysis?**
Parsing is linear in total source size. Tarjan is O(V + E). PageRank is
O(iterations × (V + E)) and converges quickly. So the tool scales linearly
with codebase size.

**What are the limitations?**
Dynamic imports (`importlib.import_module("x")`), imports constructed at
runtime, and `sys.path` manipulation aren't tracked. Import resolution is
heuristic for ambiguous short names. Complexity is estimated from decision
points rather than a full control-flow graph.

**How would you extend it?**
See the roadmap in the README: other languages, caching for large repos, a
config file, watch mode, coupling metrics. Pick one and implement it — that
commit history is what makes the repo *yours*.

**How is it tested?**
28 `unittest` tests: graph algorithms (cycles, self-loops, deep chains,
PageRank ordering), complexity counting, end-to-end analysis of temporary
fixture projects, all three report formats, and CLI exit codes. GitHub
Actions runs them on Python 3.10, 3.11, and 3.12.

## Make it your own (customization ideas)

Do a few of these before/after uploading — small, real commits turn a
template into *your* project:

1. **Rename it** or change the health-score weights and document why.
2. **Add a metric**: e.g. average function length, or % of functions with
   type hints. Touch `models.py`, `report.py`, and add a test.
3. **Change the HTML theme** colors in `report.py` (`_CSS`).
4. **Analyze a real project** you use, screenshot the dashboard, and add the
   screenshot to the README.
5. **Implement one roadmap item** (the config file is a good first one).
6. **Write the commit messages yourself** in your own words, in several
   commits (e.g. "add Tarjan SCC cycle detection", "add HTML report") rather
   than one giant "initial commit" — that history tells a story.

## Suggested GitHub repo description

> Static analysis for Python: dependency graphs, circular-import detection
> (Tarjan SCC), PageRank centrality, and complexity reports — zero
> dependencies.

Topics: `python`, `static-analysis`, `ast`, `dependency-graph`,
`code-quality`, `cli`
