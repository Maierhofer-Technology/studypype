# -*- coding: utf-8 -*-

import yaml

import job_runner
import studypype as Pype


def main():
    # Build the tree from YAML.
    yaml_file = open("basic_study.yaml", "r")
    yaml_content = yaml.safe_load(yaml_file)

    studyname = yaml_content.get('study').get('name')
    Study = Pype.Tree(studyname)
    Study.createfromYAML(yaml_content)

    # Expand parameter sweeps into grouped folders.
    Study.dissolveAllChildParamLists()

    print(Study)

    job_runner.run(Study, job_folder='tasks')

    Study.savetotxt(filename=studyname+'/'+'tree.txt')
    with open(studyname+'/'+'input.yaml', "w") as f:
        yaml_file.seek(0)
        f.write(yaml_file.read())


if __name__ == "__main__":
    main()
