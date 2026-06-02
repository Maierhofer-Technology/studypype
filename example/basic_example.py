# -*- coding: utf-8 -*-
from pathlib import Path

import job_runner
import studypype as Pype


def main():
    # Build the tree from YAML.
    yaml_path = Path("basic_study.yaml")
    yaml_content = Pype.load_yaml_file(yaml_path)

    studyname = yaml_content.get('study').get('name')
    Study = Pype.Tree(studyname)
    Study.createfromYAML(yaml_content)

    # Expand explicit !sweep markers into grouped folders.
    Study.expand_sweeps()

    print(Study)

    job_runner.run(Study, job_folder='tasks')

    Study.savetotxt(filename=studyname+'/'+'tree.txt')
    Path(studyname, "input.yaml").write_text(yaml_path.read_text(encoding="utf-8"), encoding="utf-8")


if __name__ == "__main__":
    main()
