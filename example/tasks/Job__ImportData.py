# -*- coding: utf-8 -*-

from job_registry import register_job
from job_base import Job

@register_job
class ImportData(Job):
    def func(self, path, parset, **kwargs):
        print(f"Running Job__Example at {path}")
        print(f"Parameters: {parset}")
        print(f"Extra data: {kwargs.get('datalist')}")
        # Do actual work here...
        return True  # Return True if the job succeeded
