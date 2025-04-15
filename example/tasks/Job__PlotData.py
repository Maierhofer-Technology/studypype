# -*- coding: utf-8 -*-

from job_registry import register_job
from job_base import Job

@register_job
class MultiPlot(Job):
    def func(self, path, parset, **kwargs):
        print(f"Running MultiPlot at {path}")
        print(f"Parameters: {parset}")
        print(f"Extra data: {kwargs.get('datalist')}")
        # Do actual work here...
        return True  # Return True if the job succeeded
