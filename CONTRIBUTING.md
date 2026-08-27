# Contributing to StudyPype

Thank you for helping improve StudyPype.

## Development setup

StudyPype requires Python 3.13 or newer. Clone the repository and create the
development environment with:

```bash
uv sync
```

Run the tests before submitting a change:

```bash
uv run python -m unittest discover -s tests -v
```

## YAML sweep invariant

StudyPype uses explicit YAML sweep tags:

- `!sweep` is the only parameter fan-out marker.
- Plain YAML lists are regular values.
- Files containing `!sweep` must be loaded through
  `studypype.load_yaml_file(...)` or `studypype.load_yaml(...)`.
- Do not treat ordinary lists as parameter sweeps.

Changes to sweep expansion should include tests that demonstrate both explicit
fan-out and preservation of ordinary list values.

## Pull requests

Keep changes focused, explain user-visible behavior, and update the README or
tutorial when an interface changes. New functionality should include tests.
By contributing, you agree that your contribution is licensed under the MIT
License used by this repository.
