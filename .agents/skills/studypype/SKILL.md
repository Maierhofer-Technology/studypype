---
name: studypype
description: Create, review, or debug StudyPype research workflows, YAML study files, job classes, parameter sweeps, dependency trees, and runner setup. Use when the user mentions StudyPype, `!sweep`, or a StudyPype study YAML. Do not use for generic study planning or unrelated workflow engines.
license: MIT
---

# StudyPype

Help users produce a runnable StudyPype workflow while preserving the
meaning of their parameters and the inspectable folder structure.

## Preserve sweep semantics

- Treat `!sweep` as the only parameter fan-out marker.
- Keep every plain YAML list as a regular value. Never infer a sweep merely
  because a parameter value is a list.
- Load YAML that can contain `!sweep` with `studypype.load_yaml(...)` or
  `studypype.load_yaml_file(...)`, never directly with `yaml.safe_load(...)`.
- Combine independent explicit sweeps as a Cartesian product.
- If a list's intended meaning is genuinely ambiguous, ask whether it
  represents alternatives or one vector/list value before changing it.

## Build or update a workflow

1. Inspect the user's existing study YAML, job classes, and installed
   StudyPype version before changing interfaces.
2. Define the study name and jobs in dependency order. Use `!sweep` only for
   alternatives that should produce separate job folders.
3. Implement job files as `Job__Something.py`. Import the public API with
   `from studypype import Job, register_job`, decorate the class with
   `@register_job`, and return `True` from `func(...)` only after successful
   work.
4. Build the tree with `Tree.createfromYAML(...)`, call
   `Tree.expand_sweeps()`, then execute with `studypype.job_runner.run(...)`.
5. Run from a working directory where the YAML path, task folder, and output
   paths resolve as documented. Put Windows process-based execution behind an
   `if __name__ == "__main__":` guard.
6. Verify the expanded tree before launching expensive jobs. Confirm that
   ordinary lists stayed intact, sweep labels and combinations are expected,
   and every dependency resolves.

Use `dependency: JobName*` only for an aggregate job that should run once at
the sweep group and receive all expanded predecessor results. A YAML list in a
`dependency` field names multiple dependencies; it is not a parameter sweep.

## Keep changes proportionate

Prefer a minimal example or focused patch over redesigning a user's scientific
workflow. Preserve domain-specific scripts, paths, and data conventions unless
the user asks to change them. Do not run expensive research jobs or overwrite
results without explicit authorization.

For complete syntax, fan-in/fan-out behavior, and parallel execution, read
[`README.md`](../../../README.md). For a small runnable project, inspect
[`example/`](../../../example/). For an interactive introduction, inspect the
[`tutorial`](../../../tutorial/Tutorial.ipynb).
