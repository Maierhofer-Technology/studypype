"""Registration helpers for user-defined StudyPype jobs."""

job_registry = {}

def register_job(cls):
    job_registry[cls.__name__] = cls
    return cls
