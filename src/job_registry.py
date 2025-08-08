# -*- coding: utf-8 -*-
job_registry = {}

def register_job(cls):
    job_registry[cls.__name__] = cls
    return cls
