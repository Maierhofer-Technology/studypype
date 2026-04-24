# StudyPype

Flexible node/tree structure for study pipeline definitions.

## Overview

**StudyPype** provides a simple Python implementation for managing complex data
processing pipelines using a tree and node structure. It is designed for
projects that need hierarchical or dependency-driven tasks, such as scientific
studies, measurement campaigns, or modular processing workflows.

Nodes can represent tasks, data transformations, or jobs, and can be connected
in parent-child relationships. The system supports parameter expansion
(cross-product), YAML-based tree construction, traversal, search, and
serialization.

## Features

- **Flexible Node Structure:** Define nodes with arbitrary data and connect them
  to build study trees.
- **Parameter List Expansion:** Automatically generates child nodes for all
  combinations of parameter values.
- **YAML Import:** Build tree structures directly from a YAML configuration.
- **Tree Traversal:** Iterate, search, and inspect study trees.
- **Serialization:** Export tree structure and node data as text files.

## Installation

Clone the repository and install in editable mode:

```bash
git clone https://gitlab.lrz.de/jmaierhofer/studypype.git
cd studypype
pip install -e .
```

## Example Usage

Suppose you have defined your jobs and their dependencies in a YAML file. Here
is how you can use StudyPype to create and manipulate your pipeline:

```python
from studypype import Tree

yaml_content = {
    "study": {
        "jobs": [
            {
                "Preprocess": {
                    "parameters": [{"method": "filter"}, {"cutoff": [10, 20]}],
                },
            },
            {
                "Analysis": {
                    "dependency": "Preprocess",
                    "parameters": [{"type": "fft"}],
                },
            },
        ],
    },
}

tree = Tree("StudyRoot")
tree.createfromYAML(yaml_content)
tree.dissolveAllChildParamLists()

print(tree)
print(tree.searchNode("Analysis"))
```

## Parameter Lists

StudyPype treats a list value in a job's `parameters` block as a parameter
sweep. Calling `dissolveAllChildParamLists()` expands the job into one job for
every combination of the listed values.

For example, this YAML:

```yaml
study:
  name: studies/runs/examples/filter_sweep
  jobs:
    - ReadInput:
        script: ReadInput
        parameters:
          - input_path: data/input.csv

    - Filter:
        script: BandpassFilter
        dependency: ReadInput
        parameters:
          - low_cut: [1, 2]
          - high_cut: [20, 40]

    - Plot:
        script: PlotResult
        dependency: Filter
        parameters:
          - format: png
```

expands `Filter` into four jobs:

```text
Filter_low_cut1_high_cut20
Filter_low_cut1_high_cut40
Filter_low_cut2_high_cut20
Filter_low_cut2_high_cut40
```

The child job `Plot` is cloned below each expanded `Filter` job. This keeps the
YAML concise while still producing separate output folders for every parameter
combination.

Use scalar values when a parameter should stay fixed. A YAML list always means
"expand this job" in the current StudyPype model.

## Dependencies

StudyPype builds a tree from `dependency` entries. For most workflows, a job
only needs to declare its direct predecessor:

```yaml
- ReadInput:
    script: ReadInput

- Compute:
    script: ComputeResult
    dependency: ReadInput
    parameters:
      - alpha: [10, 20, 40]

- MakeVideo:
    script: MakeVideo
    dependency: Compute
```

After expansion, `MakeVideo` is cloned under each expanded `Compute` job. The
ancestor `ReadInput` is already part of that path, so user code or a runner can
walk the parent chain if it needs input metadata from earlier jobs.

When a `dependency` list is used, the first dependency defines the tree location
of the job. Additional dependencies can be useful for runner implementations
that pass extra parent folders to a job, but they should not be used just to
repeat ancestors that are already implied by the tree.

## Tree Shape And DAGs

StudyPype is currently strongest for tree-shaped studies with parameter sweeps.
This works well for workflows like:

```text
ReadInput -> Compute_alpha10 -> MakeVideo
          -> Compute_alpha20 -> MakeVideo
          -> Compute_alpha40 -> MakeVideo
```

For richer pipelines with true fan-in, shared children, or dependencies between
expanded parameter combinations, a future StudyPype upgrade would be useful. A
stronger DAG model could keep stable node ids after expansion, resolve multiple
parents explicitly, and let runners ask for "the expanded parent that produced
this child" without project-specific helper code.
