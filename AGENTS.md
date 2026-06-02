# AGENTS.md

StudyPype v3 uses explicit YAML sweep tags.

- `!sweep` is the only parameter fan-out marker.
- Plain YAML lists are regular values.
- Study files with `!sweep` must be loaded with `studypype.load_yaml_file(...)` or `studypype.load_yaml(...)`.
- Do not reintroduce implicit list sweeps.
