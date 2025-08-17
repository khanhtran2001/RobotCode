# Robot Framework Keyword Analyzer

A lightweight, extensible toolkit to parse Robot Framework projects, build a searchable keyword index (across suites and resources), and surface how and where keywords are defined and used. It supports flexible Robot keyword matching (case-insensitive, spaces vs underscores), recursive resource resolution with circular dependency protection, and rich dependency/usage analysis.

- Core modules: Parser, Registry, Resource Resolver, Analyzer
- Optional: Streamlit UI for keyword search and inspection
- Optional: Explainer service to format results for documentation or LLM prompts

---------------------------------------

## Key Features

- Robust parsing of .robot/.txt files:
  - Sections: Settings, Variables, Test Cases, Keywords
  - Test case settings: [Documentation], [Tags], [Setup], [Teardown]
  - Keyword settings: [Documentation], [Arguments], [Return], [Tags], [Timeout]
- Keyword matching aligned with Robot conventions:
  - Case-insensitive matching
  - Spaces and underscores treated equivalently
  - Normalizes multiple spaces
- Cross-file resource handling:
  - Resolves nested Resource imports recursively
  - Detects and prevents circular dependencies
  - Caches parsed resources for performance
- Keyword usage analysis:
  - Tracks where keywords are used (test cases and other keywords)
  - Distinguishes user-defined vs library/builtin calls
  - Computes direct and reverse dependencies
- Search:
  - Exact and “contains” search
  - Fuzzy search for misspellings (“Did you mean…” suggestions)
- Streamlit demo for discovery and inspection (no LLM needed)
- Pytest test suite covering parsing, matching, resources, and performance

---------------------------------------

## Project Structure

```
src/
  robot_analyzer/
    __init__.py
    models.py          # Keyword, TestCase, RobotFile, normalization helpers
    parser.py          # Robot file parsing
    registry.py        # Keyword registry + fuzzy search
    resolver.py        # Resource resolution + circular detection
    analyzer.py        # High-level analysis, dependencies, usage
    explainer.py       # Optional: formatting outputs for docs/LLM
    exceptions.py      # Custom exceptions

examples/
  keyword_explainer_demo.py  # End-to-end example

streamlit_app.py      # Streamlit UI for keyword search & inspection (no LLM)

tests/                # Pytest suite and sample .robot files
```

---------------------------------------

## Installation

Prerequisites:
- Python 3.8+ recommended
- pip

Install in editable mode:
```bash
pip install -e ".[dev]"
```

Install Streamlit for the demo app:
```bash
pip install streamlit
```

Run the Streamlit app:
```bash
streamlit run streamlit_app.py
```

---------------------------------------

## Quick Start (Python API)

Minimal API usage to analyze a suite and query keywords:

```python
from robot_analyzer import KeywordAnalyzer

analyzer = KeywordAnalyzer(debug=True)

# Analyze single file or a whole directory (recursively discovers resource files)
analyzer.analyze_file("/path/to/main.robot")
# or
# analyzer.analyze_directory("/path/to/tests")

# Exact lookup (normalized, no fuzzy fallback)
info = analyzer.get_keyword_info("Login With Valid Credentials", allow_fuzzy=False)
if not info:
    # Fuzzy search & suggestions
    print("Not found. Fuzzy matches:", analyzer.search_keywords_fuzzy("login cred"))
    print("Suggestions:", analyzer.get_keyword_suggestions("login cred"))
else:
    print(info['name'], info['signature'])
    print("Defined in:", info['file_path'], "line", info['line_number'])
    print("Usage count:", info['usage_count'])
    print("Implementation:\n", info['implementation'])

# Dependencies
deps = analyzer.get_keyword_dependencies("Login With Valid Credentials")
print("Calls:", deps.get("direct_dependencies", []))
print("Called by:", deps.get("reverse_dependencies", []))
```

---------------------------------------

## Streamlit Demo (Search Only)

The app lets you:
- Analyze a file or directory, or upload .robot/.txt files
- Search keywords in three modes: Exact, Contains, Fuzzy
- Inspect a keyword’s signature, docs, steps, usage examples, and dependencies

Run:
```bash
streamlit run streamlit_app.py
```

In the sidebar:
- Choose source (File path, Directory path, or Upload files)
- Click Analyze
- Use the main search box to discover and inspect keywords

Notes:
- Use Directory path to automatically pick up resource files via Settings → Resource.
- Upload mode writes files to a temp folder so resource imports resolve.

---------------------------------------

## How It Works

### 1) Parsing (parser.py)
- Reads Robot files and splits by sections: Settings, Variables, Test Cases, Keywords.
- Extracts:
  - Settings: Resource, Library, Documentation
  - Variables: basic scalar/list/dict assignment text captured
  - Test cases: name, documentation, tags, setup/teardown, steps
  - Keywords: name, documentation, arguments, returns, tags, timeout, steps
- Steps are tokenized by tabs or by 2+ spaces, consistent with common RF formatting.

Note: Current parser supports traditional space/tab-separated syntax. Pipe-separated tables are not yet implemented.

### 2) Normalization (models.py)
Robot keywords are matched by:
- Case-insensitivity
- Spaces vs underscores are treated the same
- Extra spaces are collapsed

We normalize names via:
- lowercasing
- replace underscores with spaces
- collapse multiple spaces to a single space
This ensures “Login_User”, “login user”, and “LOGIN  USER” all match.

### 3) Registry (registry.py)
- Stores all user-defined keywords found across all files.
- Finds keywords by normalized name (exact) and via fuzzy matching.
- “Did you mean?” suggestions use similarity scoring.

### 4) Resource Resolution (resolver.py)
- Resolves Settings → Resource paths relative to:
  - The current file’s directory
  - Known base paths (e.g., the scanned directory)
  - Absolute paths
- Recursively loads nested resources (A → B → C → …)
- Detects cycles using a resolution stack and returns gracefully with warnings.
- Caches parsed files to avoid re-parsing.

### 5) Analysis (analyzer.py)
- Registers keywords from the main file and all resolved resources.
- Extracts keyword usages:
  - In test cases: every step’s first token is treated as a keyword call; setup/teardown are recorded too.
  - In user keywords: steps that call other keywords are tracked, building a call graph.
- Distinguishes:
  - User-defined keywords (registered in the registry)
  - Library/Builtin: not registered, but included in reports with a readable name
- Provides:
  - get_keyword_info(name, allow_fuzzy=False) → full metadata, code, usage examples
  - search_keywords(term) → contains search (normalized)
  - search_keywords_fuzzy(term) → fuzzy results
  - get_keyword_suggestions(term) → “Did you mean…”
  - get_keyword_dependencies(name) → direct and reverse dependencies
  - get_unused_keywords() → user-defined keywords with zero usage

Behavioral detail: get_keyword_info defaults to exact matching (allow_fuzzy=False). The Streamlit app uses fuzzy where helpful for UX, while tests can rely on exactness.

---------------------------------------

## Public API Reference

### KeywordAnalyzer
- analyze_file(path: str) → None
- analyze_directory(path: str) → None
- get_keyword_info(name: str, allow_fuzzy: bool = False, threshold: float = 0.6) → dict | None
- search_keywords(term: str) → list[str]
- search_keywords_fuzzy(term: str, threshold: float = 0.6) → list[str]
- get_keyword_suggestions(term: str, max_suggestions: int = 5) → list[str]
- get_keyword_dependencies(name: str) → dict
- get_unused_keywords() → list[str]
- get_analysis_stats() → dict

Keyword info dict fields (subset):
- name, normalized_name, signature, documentation
- arguments, return_values, implementation
- keyword_type, file_path, line_number
- usage_count, usage_examples (with file and step context)
- keywords_called, keywords_calling
- tags, timeout

### Exceptions
- RobotParserError (base)
- ResourceNotFoundError
- CircularDependencyError
- KeywordNotFoundError
- InvalidKeywordArgumentsError
- ParseError

---------------------------------------

## Testing

We provide a pytest suite to validate:
- Parsing and normalization
- Registry exact/contains/fuzzy behavior
- Resource resolution (nested and circular)
- Usage tracking and dependency graphs
- Performance on large keyword sets

Run tests:
```bash
pip install -r requirements-test.txt
pytest -v
pytest --cov=robot_analyzer --cov-report=term-missing
```

Common markers (if configured in pytest.ini):
- integration, performance, slow

---------------------------------------

## Examples

Example: end-to-end Python script
```python
from robot_analyzer import KeywordAnalyzer

analyzer = KeywordAnalyzer(debug=False)
analyzer.analyze_directory("tests/")   # or analyze_file("tests/main.robot")

print("Search (contains):", analyzer.search_keywords("login"))
print("Fuzzy search:", analyzer.search_keywords_fuzzy("Logn Usr"))

info = analyzer.get_keyword_info("Login With Valid Credentials", allow_fuzzy=True)
if info:
    print(info['signature'])
    print(info['implementation'])
    print("Used in:", len(info['usage_examples']), "places")

deps = analyzer.get_keyword_dependencies("Login With Valid Credentials")
print("Calls:", deps.get("direct_dependencies", []))
print("Called by:", deps.get("reverse_dependencies", []))
```

Example: Streamlit (search only)
```bash
streamlit run streamlit_app.py
```

---------------------------------------

## Troubleshooting

- zsh error with extras: zsh: no matches found: .[dev]
  - Use quotes: pip install -e ".[dev]"
- “Keyword not found” but you expect fuzzy matching:
  - Call get_keyword_info(name, allow_fuzzy=True) or use search_keywords_fuzzy()
- Missing resource files:
  - The resolver logs warnings and continues with what's available. Verify relative paths are correct from the importing file.
- Ambiguous/duplicate keyword names:
  - Registry stores the last registered version (logs a warning showing the conflict). Consider renaming or scoping resources.
- Pipe-separated syntax:
  - Current parser supports tabs and multi-space separation. Pipe tables are not yet supported.

---------------------------------------

## Performance Tips

- Prefer analyze_directory on the top-level tests directory to build a single index of all keywords.
- Large projects: the registry caches parsed resources, but repeated re-analysis will re-parse; keep the analyzer alive between runs (as in Streamlit).
- Fuzzy search runs similarity checks across all keywords; for very large sets, keep the threshold ≥ 0.6 for practical performance.

---------------------------------------

## Extensibility & Roadmap

- Add full support for pipe-separated table syntax
- Better variable/argument parsing and type inference
- Richer library keyword metadata (e.g., introspecting Python libraries)
- CLI tool for batch reporting (JSON/HTML outputs)
- Graph visualizations of keyword dependencies

---------------------------------------

## Contributing

- Fork and create a feature branch
- Add or update tests for your changes
- Run tests and linters
- Submit a PR with a clear description

Dev setup:
```bash
pip install -e ".[dev]"
pytest -v
```

---------------------------------------

## License

MIT License. See LICENSE for details.

---------------------------------------

## Summary

This project gives you a practical, developer-friendly way to:
- Parse Robot Framework suites and resources
- Index and search keywords robustly
- Understand where keywords are defined and used
- Inspect dependencies and usage patterns
- Explore interactively via a Streamlit UI

It’s easy to integrate, test, and extend—and focuses on the real-world needs of working with Robot Framework at scale.