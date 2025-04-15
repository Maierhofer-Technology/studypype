# -*- coding: utf-8 -*-

import StudyPype as Pype
import job_runner
import yaml
# %% Tree mit yaml aufbauen
import yaml

yaml_file = open("basic_study.yaml", 'r')
yaml_content = yaml.safe_load(yaml_file)

# create trees
studyname = yaml_content.get('study').get('name')
Study = Pype.Tree(studyname)
Study.createfromYAML(yaml_content)

# Dissolve combinatoric parametersets as siblings
Study.dissolveAllChildParamLists()
#%%
print(Study)

job_runner.run(Study, job_folder='tasks')
#%%
Study.savetotxt(filename=studyname+'/'+'tree.txt')
with open(studyname+'/'+'input.yaml', "w") as f:
     yaml_file.seek(0)
     f.write(yaml_file.read())    
