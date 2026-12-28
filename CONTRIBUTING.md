# Contributing

Thanks for your interest in CodeGraph Analyzer!

## Getting started

The project has **zero runtime dependencies** — you only need Python 3.10+.

```bash
git clone https://github.com/<your-username>/codegraph-analyzer.git
cd codegraph-analyzer
python -m unittest discover -s tests -v
```

## Making changes

1. Create a branch: `git checkout -b feature/my-improvement`
2. Make your change and add or update tests in `tests/`.
3. Run the full test suite and make sure everything passes.
4. Try the CLI on the sample project:
   `python -m codegraph analyze examples/sample_project --format html --output report.html`
5. Open a pull request describing what changed and why.

## Style

- Follow PEP 8, use type hints, and write docstrings for public functions.
- Prefer the standard library over new dependencies.
- Keep algorithms documented: if you add one, explain its complexity in
  the docstring (see `codegraph/graph.py` for examples).
