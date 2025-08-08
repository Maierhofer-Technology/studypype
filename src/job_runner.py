# -*- coding: utf-8 -*-
import os
import sys
import importlib.util
from job_registry import job_registry

def create_folderstructure(Study):
    for job in Study:
        print(job.getLocation(Study))
        directory = os.path.normpath(job.getLocation(Study))
        if not os.path.exists(directory):
            os.makedirs(directory)

def import_jobs_from_folder(folder_path):
    abs_folder = os.path.abspath(folder_path)
    sys.path.insert(0, abs_folder)

    for filename in os.listdir(abs_folder):
        if filename.startswith("Job__") and filename.endswith(".py"):
            module_name = filename[:-3]
            file_path = os.path.join(abs_folder, filename)

            spec = importlib.util.spec_from_file_location(module_name, file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

    sys.path.pop(0)

def collect_parent_paths(job, root):
    """Collect paths of parent jobs for DAG support."""
    paths = []
    if 'dependency' in job.data:
        dependencies = job.data['dependency']
        if not isinstance(dependencies, list):
            dependencies = [dependencies]
        for parent_name in dependencies:
            parent_node = root.nodes_by_name.get(parent_name)
            if parent_node:
                paths.append(parent_node.getLocation(root))
    return paths


def run(Study, job_folder='nodes'):
    create_folderstructure(Study)
    import_jobs_from_folder(job_folder)

    for job in Study:
        script_name = job.data.get('script')
        cls = job_registry.get(script_name)

        if cls is None:
            print(f"Error: No registered job class for script '{script_name}'")
            continue

        instance = cls()

        # Directly collect input paths from dependencies
        parent_paths = collect_parent_paths(job, Study)

        # If a dependency exists, use the parent paths as input; otherwise, no input data.
        datalist = parent_paths if parent_paths else []

        # Remove duplicates
        datalist = list(sorted(set(datalist)))

        instance.run(
            path=job.getLocation(Study),  # Job output path
            _parset=job.data,  # Job data for parameters and other settings
            datalist=datalist  # Optional datalist, passed through kwargs
        )
