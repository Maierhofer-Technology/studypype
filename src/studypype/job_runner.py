"""Load and execute StudyPype jobs."""

import concurrent.futures
import importlib
import os
import sys
import importlib.util

from .job_registry import job_registry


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


def load_jobs(job_folder=None, job_loader=None):
    if job_folder:
        import_jobs_from_folder(job_folder)

    if job_loader is None:
        return

    if callable(job_loader):
        job_loader()
        return

    module_name, function_name = job_loader.rsplit(".", 1)
    loader_module = importlib.import_module(module_name)
    getattr(loader_module, function_name)()


def collect_parent_paths(job, root):
    """Collect paths of tree ancestors and declared dependencies."""
    paths = []
    seen = set()

    def add_path(path):
        if path and path not in seen:
            seen.add(path)
            paths.append(path)

    def add_ancestors(node):
        for parent_node in getattr(node, 'parents', []):
            add_path(parent_node.getLocation(root))
            add_ancestors(parent_node)

    add_ancestors(job)

    dependencies = job.data.get('dependency')
    if not dependencies:
        return paths

    if not isinstance(dependencies, list):
        dependencies = [dependencies]

    for parent_name in dependencies:
        if _has_ancestor_named(job, _dependency_base_name(parent_name)):
            continue

        for parent_node in _dependency_nodes(root, parent_name):
            if parent_node.data.get('script') is not None:
                add_path(parent_node.getLocation(root))
            else:
                for child in parent_node:
                    if child is not parent_node and child.data.get('script') is not None:
                        add_path(child.getLocation(root))

    return paths


def run(Study, job_folder='nodes', job_loader=None, max_workers=None):
    max_workers = _resolve_max_workers(Study, max_workers)
    create_folderstructure(Study)

    jobs = [job for job in Study if job.data.get('script') is not None]
    prerequisites = _collect_prerequisites(jobs, Study)

    if max_workers <= 1:
        load_jobs(job_folder=job_folder, job_loader=job_loader)
        _run_serial(jobs, prerequisites, Study)
    else:
        _run_parallel(jobs, prerequisites, Study, job_folder, job_loader, max_workers)


def _resolve_max_workers(Study, max_workers):
    if max_workers is None:
        yaml_content = getattr(Study, '_yaml_content', {}) or {}
        max_workers = yaml_content.get('study', {}).get('max_workers', 1)

    if max_workers in (None, False):
        return 1

    return max(1, int(max_workers))


def _run_serial(jobs, prerequisites, Study):
    pending = set(jobs)
    completed = set()

    while pending:
        runnable = _runnable_jobs(jobs, pending, completed, prerequisites)
        if not runnable:
            raise RuntimeError("No runnable StudyPype jobs. Check dependencies.")

        for job in runnable:
            pending.remove(job)
            _run_job_in_current_process(job, Study)
            completed.add(job)


def _run_parallel(jobs, prerequisites, Study, job_folder, job_loader, max_workers):
    pending = set(jobs)
    completed = set()
    running = {}

    print(f"Running StudyPype jobs with max_workers={max_workers}")
    with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
        while pending or running:
            runnable = _runnable_jobs(jobs, pending, completed, prerequisites)

            while runnable and len(running) < max_workers:
                job = runnable.pop(0)
                pending.remove(job)
                print(f"Running job: {job.ident}")
                future = executor.submit(
                    _run_job_in_worker,
                    job.data.get('script'),
                    job.getLocation(Study),
                    job.data,
                    collect_parent_paths(job, Study),
                    job_folder,
                    job_loader,
                )
                running[future] = job

            if not running:
                raise RuntimeError("No runnable StudyPype jobs. Check dependencies.")

            done, _ = concurrent.futures.wait(
                running,
                return_when=concurrent.futures.FIRST_COMPLETED,
            )
            for future in done:
                job = running.pop(future)
                future.result()
                completed.add(job)


def _runnable_jobs(jobs, pending, completed, prerequisites):
    runnable = [
        job
        for job in jobs
        if job in pending and prerequisites[job].issubset(completed)
    ]
    return runnable


def _run_job_in_current_process(job, Study):
    script_name = job.data.get('script')
    print(f"Running job: {job.ident}")
    _execute_job(
        script_name=script_name,
        path=job.getLocation(Study),
        job_data=job.data,
        datalist=collect_parent_paths(job, Study),
    )


def _run_job_in_worker(script_name, path, job_data, datalist, job_folder, job_loader):
    load_jobs(job_folder=job_folder, job_loader=job_loader)
    _execute_job(script_name, path, job_data, datalist)


def _execute_job(script_name, path, job_data, datalist):
    cls = job_registry.get(script_name)

    if cls is None:
        print(f"Error: No registered job class for script '{script_name}'")
        return

    instance = cls()

    instance.run(
        path=path,
        _parset=job_data,
        datalist=datalist if datalist else [],
    )


def _collect_prerequisites(jobs, root):
    job_set = set(jobs)
    prerequisites = {}

    for job in jobs:
        job_prerequisites = set()
        _add_executable_ancestors(job, root, job_set, job_prerequisites)
        _add_declared_dependencies(job, root, job_set, job_prerequisites)
        prerequisites[job] = job_prerequisites

    return prerequisites


def _add_executable_ancestors(job, root, job_set, prerequisites):
    for parent_node in getattr(job, 'parents', []):
        if parent_node in job_set:
            prerequisites.add(parent_node)
        _add_executable_ancestors(parent_node, root, job_set, prerequisites)


def _add_declared_dependencies(job, root, job_set, prerequisites):
    dependencies = job.data.get('dependency')
    if not dependencies:
        return

    if not isinstance(dependencies, list):
        dependencies = [dependencies]

    for parent_name in dependencies:
        if _has_ancestor_named(job, _dependency_base_name(parent_name)):
            continue

        for parent_node in _dependency_nodes(root, parent_name):
            if _is_ancestor(parent_node, job):
                continue

            if parent_node in job_set:
                prerequisites.add(parent_node)
                continue

            for child in parent_node:
                if child is not job and child in job_set:
                    prerequisites.add(child)


def _dependency_nodes(root, name):
    name = _dependency_base_name(name)
    nodes_by_name_all = getattr(root, 'nodes_by_name_all', None)
    if nodes_by_name_all is not None:
        return nodes_by_name_all.get(name, [])

    node = root.nodes_by_name.get(name)
    if node is None:
        return []
    return [node]


def _dependency_base_name(name):
    if isinstance(name, str) and name.endswith("*"):
        return name[:-1]
    return name


def _is_ancestor(possible_ancestor, node):
    for parent_node in getattr(node, 'parents', []):
        if parent_node is possible_ancestor or _is_ancestor(possible_ancestor, parent_node):
            return True
    return False


def _has_ancestor_named(node, ident):
    for parent_node in getattr(node, 'parents', []):
        if parent_node.ident == ident or _has_ancestor_named(parent_node, ident):
            return True
    return False
