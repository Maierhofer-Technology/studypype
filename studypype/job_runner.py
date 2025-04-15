# -*- coding: utf-8 -*-
import os
import sys
import importlib.util
from job_registry import job_registry

# %% Ordnerstruktur bauen lassen
def create_folderstructure(Study):
    for job in Study:
        print(job.getLocation(Study))
        directory = os.path.normpath(job.getLocation(Study))
        if not os.path.exists(directory):
            os.makedirs(directory)

#%%

def import_jobs_from_folder(folder_path):
    """
    Dynamically import all Python modules in a given folder (e.g., './nodes/')
    that start with 'Job__'.
    """
    abs_folder = os.path.abspath(folder_path)
    sys.path.insert(0, abs_folder)  # Temporarily add to path

    for filename in os.listdir(abs_folder):
        if filename.startswith("Job__") and filename.endswith(".py"):
            module_name = filename[:-3]
            file_path = os.path.join(abs_folder, filename)

            spec = importlib.util.spec_from_file_location(module_name, file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

    sys.path.pop(0)
# %%    
def collect_paths(Study, jobdata):
    """Extract datalist based on 'data' or 'dataprefix' fields."""
    datalist = []

    if 'data' in jobdata:
        jobcategory = jobdata.get('data')
        if isinstance(jobcategory, list):
            for cat in jobcategory:
                datalist.extend(Study.searchNode(cat))
        else:
            datalist = Study.searchNode(jobcategory)
    elif 'dataprefix' in jobdata:
        prefix = jobdata['dataprefix']
        for node in Study:
            if node.ident.startswith(prefix):
                datalist.extend(Study.searchNode(node.ident))

    return datalist


def run(Study, job_folder='nodes'):
    create_folderstructure(Study)
    # First load all user-defined job classes
    import_jobs_from_folder(job_folder)

    for job in Study:
        script_name = job.data.get('script')
        cls = job_registry.get(script_name)

        if cls is None:
            print(f"Error: No registered job class for script '{script_name}'")
            continue

        instance = cls()

        datalist = collect_paths(Study, job.data) if any(
            k in job.data for k in ['data', 'dataprefix']
        ) else None

        instance.run(job.getLocation(Study), job.data, datalist=datalist)