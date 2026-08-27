"""Base class for StudyPype jobs."""

import os

class Job:
    """
    Base class for all jobs in the StudyPype.
    Implements generic run logic and .finish file tracking.
    """

    def run(self, path, _parset, **kwargs):
        parset = {
            k: v
            for d in _parset.get('parameters', list())
            for k, v in d.items()
        }
        recalculate = _parset.get('recalculate')

        if not os.path.exists(os.path.join(path, '.finish')) or recalculate:
            success = self.func(path, parset, **kwargs)
            if success:
                open(os.path.join(path, '.finish'), 'w+').close()

    def func(self, path, parset, **kwargs):
        """To be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement 'func'.")
