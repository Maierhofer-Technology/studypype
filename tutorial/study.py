"""Small executable StudyPype tutorial."""

import studypype as Pype


STUDY_YAML = """
study:
  name: results/TutorialStudy
  jobs:
    - Import:
        script: ImportData
        parameters:
          - point: [0.0, 1.0, 2.0]

    - Filter:
        script: FilterData
        dependency: Import
        parameters:
          - cutoff_hz: !sweep [5, 10]

    - Plot:
        script: PlotData
        dependency: Filter
"""


def main():
    yaml_content = Pype.load_yaml(STUDY_YAML)
    study = Pype.Tree(yaml_content["study"]["name"])
    study.createfromYAML(yaml_content)
    study.expand_sweeps()
    print(study)


if __name__ == "__main__":
    main()
