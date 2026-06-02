# StudyPype

StudyPype is a small helper for research workflows that are easiest to
understand as folders.

You describe a study in YAML. StudyPype builds a tree, creates the folder
structure, and runs one Python job class per executable node. Intermediate
results stay next to the step that produced them, so it is easy to inspect a
run afterwards.

## Install

For editable development:

```powershell
uv sync
```

StudyPype v3 requires Python 3.13 or newer.

## Version 3 Sweep Syntax

StudyPype v3 uses explicit YAML tags for parameter sweeps. A value is swept only
when it is tagged with `!sweep`.

Plain YAML lists are regular values:

```yaml
parameters:
  - point: [0.0, 1.0, 2.0]
```

Explicit scalar sweep:

```yaml
parameters:
  - cutoff_hz: !sweep [5, 10, 20]
```

Explicit nested coordinate sweep:

```yaml
parameters:
  - plane:
      origin: !sweep
        - [0.0, 0.0, 0.0]
        - [0.0, 0.02, 0.0]
      normal: [0.0, 1.0, 0.0]
```

Explicit paired-object sweep:

```yaml
parameters:
  - plane: !sweep
      longitudinal:
        origin: [0.0, 0.0, 0.0]
        normal: [0.0, 1.0, 0.0]
      transverse:
        origin: [0.0, 0.0, 0.0]
        normal: [1.0, 0.0, 0.0]
```

Use the paired-object form when values must stay coupled. Independent `!sweep`
tags are combined as a Cartesian product.

Mapping keys become the folder labels for mapped sweeps. Sequence values are
formatted into stable folder labels automatically.

## Breaking Changes In v3

- Implicit list sweeps were removed.
- Plain YAML lists are now always regular values unless tagged with `!sweep`.
- Use `Tree.expand_sweeps()` instead of the old list-expansion method.
- Load study YAML through `studypype.load_yaml_file(...)` or `studypype.load_yaml(...)`.

## Loading YAML

Because `!sweep` is a StudyPype-specific YAML tag, load study files with
StudyPype:

```python
import studypype as Pype

yaml_content = Pype.load_yaml_file("study.yaml")
```

Do not use `yaml.safe_load(...)` for StudyPype study files that may contain
`!sweep`; PyYAML does not know that tag by default.

## Minimal Example

```yaml
study:
  name: results/FilterStudy
  max_workers: 2
  jobs:
    - RawData:
        script: ImportData
        recalculate: true
        parameters:
          - source: Measurement1.csv

    - Filter:
        script: ClipData
        dependency: RawData
        recalculate: true
        parameters:
          - cutoff_hz: !sweep [5, 10]
          - window_s: 2

    - Plot:
        script: MultiPlot
        dependency: Filter
        parameters:
          - export: png
```

After expansion, the folder tree is:

```text
results/FilterStudy/
  RawData/
    Filter/
      cutoff_hz5/
        Plot/
      cutoff_hz10/
        Plot/
```

`Filter` is the implicit group folder. The executable jobs are `cutoff_hz5` and
`cutoff_hz10`. `Plot` is copied below each parameter combination.

## Running A Study

```python
import job_runner
import studypype as Pype

yaml_content = Pype.load_yaml_file("study.yaml")
study_name = yaml_content["study"]["name"]
study = Pype.Tree(study_name)
study.createfromYAML(yaml_content)
study.expand_sweeps()

job_runner.run(study, job_folder="tasks")
```

With `max_workers > 1`, the runner uses Python processes. On Windows, keep the
runner call inside an `if __name__ == "__main__":` block.

## Writing Jobs

Job classes live in Python files named `Job__Something.py`. The class name is
used in the YAML `script` field.

```python
from job_base import Job
from job_registry import register_job


@register_job
class ClipData(Job):
    def func(self, path, parset, **kwargs):
        print(path)
        print(parset)
        print(kwargs.get("datalist"))
        return True
```

`path` is the output folder for the current job. `parset` is a flat dictionary
made from the YAML `parameters`. `datalist` contains output folders from tree
ancestors and declared dependencies.

## Migration Note For Agents

StudyPype v3 removed implicit list sweeps. If you see an old study like this:

```yaml
parameters:
  - alpha: [1, 2, 3]
```

and it was meant to fan out, migrate it to:

```yaml
parameters:
  - alpha: !sweep [1, 2, 3]
```

If the list is a coordinate, vector, sample list, or other regular value, leave
it untagged.

## Dependencies And Folders

A single dependency places the job below its predecessor:

```yaml
- Compute:
    script: ComputeResult
    parameters:
      - alpha: !sweep [10, 20]

- MakeVideo:
    script: MakeVideo
    dependency: Compute
```

If `Compute` has an explicit `!sweep`, `MakeVideo` is copied under every
expanded combination:

```text
ReadInput/
  Compute/
    alpha10/
      MakeVideo/
    alpha20/
      MakeVideo/
```

When a job depends on multiple previous jobs, StudyPype keeps the result tree
simple: the job is placed under the nearest common folder of those dependencies.

```yaml
- CompareMethods:
    script: CompareMethods
    dependency: [Linear, Riesz]
```

For a tree with `Linear` and `Riesz` below `ReadInputFrames`, the comparison
folder becomes:

```text
ReadInputFrames/
  Linear/
  Riesz/
  CompareMethods/
```

This keeps fan-out easy to navigate and gives fan-in jobs a predictable place
without turning the visible results into a full graph.

When a dependency ends with `*`, the job is placed once at the parameter sweep
group and receives every expanded result with that job name in `datalist`.

```yaml
- Filter:
    script: BandpassFilter
    parameters:
      - in_h5_path: !sweep [patient_a.h5, patient_b.h5]

- Align:
    script: AlignBeats
    dependency: Filter

- PlotAll:
    script: PlotAlignedBeats
    dependency: Align*
```

The folder tree becomes:

```text
Filter/
  in_h5_pathpatient_a.h5/
    Align/
  in_h5_pathpatient_b.h5/
    Align/
  PlotAll/
```

Use the `*` form for aggregate plots, summary tables, and reports that combine
all parameter or patient runs from the predecessor.

## Parallel Runs

StudyPype reads `study.max_workers` from the YAML:

```yaml
study:
  name: results/MyStudy
  max_workers: 3
```

With `max_workers > 1`, the runner uses Python processes. A job starts when all
of its executable ancestors and declared dependencies have finished. This means
parameter combinations can run at the same time after their shared input step is
done, while follow-up jobs still wait for their own parent result.

Choose `max_workers` conservatively for large image or video studies. Running
more jobs in parallel also multiplies memory use.
