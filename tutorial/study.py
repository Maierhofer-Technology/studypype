# -*- coding: utf-8 -*-
import StudyPype as Pype
from tasks.JobFactory import factory
# %% Tree mit yaml aufbauen
import yaml

yaml_file = open("StudyPype_ECSW_simple.yaml", 'r')
yaml_content = yaml.safe_load(yaml_file)

# create trees
studyname = yaml_content.get('study').get('name')
Study = Pype.Tree(studyname)
Study.createfromYAML(yaml_content)

# Dissolve combinatoric parametersets as siblings
Study.dissolveAllChildParamLists()
#%%
#print(Study)
Study.savetotxt(filename=studyname+'.txt')

# %% Ordnerstruktur bauen lassen
import os

for job in Study:
    print(job.getLocation(Study))
    directory = os.path.normpath(job.getLocation(Study))
    if not os.path.exists(directory):
        os.makedirs(directory)
    
#%% Jobs von factory bereitstellen lassen und durchführen

for job in Study:
    #create Instanz of job from name
    class_ = factory(job.data['script'])
    instance = class_()

    #run Job
    instance.run(job.getLocation(Study),job.data)
    
#%% Evaluation Job
StudyEval = Pype.EvalTree(Study)
StudyEval.createfromYAML(yaml_content)
    
for evalj in StudyEval:
    #create Instanz of job from name
    class_ = factory(evalj.data['script'])
    instance = class_(Study)
    
    jobcategory = evalj.data['data']
    pathlist = list()
    if type(jobcategory) is list:
        for jobcat in jobcategory:
            pathlist.extend(Study.searchident(jobcat))
    else:
        pathlist = Study.searchident(jobcategory)
    
    directory=os.path.normpath(os.path.commonprefix(pathlist)+'/'+evalj.ident)
    if not os.path.exists(directory):
        os.makedirs(directory)
    #run Job
    instance.run(directory,pathlist,evalj.data)