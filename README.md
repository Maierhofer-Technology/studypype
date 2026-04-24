# StudyPype

StudyPype is a small helper for research workflows that are easiest to
understand as folders.

You describe a study in YAML. StudyPype builds a tree, creates the folder
structure, and runs one Python job class per executable node. Intermediate
results stay next to the step that produced them, so it is easy to inspect a
run afterwards.

The project is intentionally simple:

- one YAML file defines the study
- one job node usually writes one output folder
- parameter sweeps become readable subfolders
- follow-up jobs are copied under every parameter combination
- fan-in jobs can depend on more than one previous job

## Install

For editable development:

```powershell
uv sync
```

or with plain Python:

```powershell
pip install -e .
```

## Minimal Example

Run the bundled example from the `example` folder:

```powershell
cd example
uv run python basic_example.py
```

The example YAML is:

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
          - cutoff_hz: [5, 10]
          - window_s: 2

    - Plot:
        script: MultiPlot
        dependency: Filter
        parameters:
          - export: png
```

`cutoff_hz: [5, 10]` is a parameter sweep. After expansion, the folder tree is:

```text
results/FilterStudy/
  RawData/
    Filter/
      cutoff_hz5/
        Plot/
      cutoff_hz10/
        Plot/
```

`Filter` is the implicit group folder. The real executable jobs are
`cutoff_hz5` and `cutoff_hz10`. `Plot` is copied below each parameter
combination, which is normally what you want for post-processing every result
separately.

`max_workers: 2` lets StudyPype run independent jobs in parallel. Use
`max_workers: 1` or remove the line for serial execution. On Windows, keep the
runner call inside an `if __name__ == "__main__":` block when using parallel
workers.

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

## Parameter Sweeps

Any list value in `parameters` means "make one job for each value".

```yaml
- Riesz:
    script: ComputeRiesz
    dependency: ReadInputFrames
    parameters:
      - alpha: [10, 20, 40]
      - spatial_blur_sigma: [1.0, 2.0, 3.0]
```

This creates:

```text
Riesz/
  alpha10_spatial_blur_sigma1.0/
  alpha10_spatial_blur_sigma2.0/
  alpha10_spatial_blur_sigma3.0/
  alpha20_spatial_blur_sigma1.0/
  ...
```

Use scalar values for fixed parameters. If a scientific parameter is naturally a
range, prefer explicit names such as `start_frame` and `stop_frame`; YAML lists
are reserved for sweeps.

## Dependencies And Folders

A single dependency places the job below its predecessor:

```yaml
- Compute:
    script: ComputeResult
    dependency: ReadInput

- MakeVideo:
    script: MakeVideo
    dependency: Compute
```

If `Compute` has a parameter sweep, `MakeVideo` is copied under every expanded
combination:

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
      - in_h5_path: [patient_a.h5, patient_b.h5]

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
