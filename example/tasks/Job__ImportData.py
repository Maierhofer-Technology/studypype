# -*- coding: utf-8 -*-

from studypype import Job, register_job

@register_job
class ImportData(Job):
    def func(self, path, parset, **kwargs):
        print(f"Running Job__Example at {path}")
        print(f"Parameters: {parset}")
        print(f"Extra data: {kwargs.get('datalist')}")
        # Do actual work here...
        return True  # Return True if the job succeeded
