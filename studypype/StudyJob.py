# -*- coding: utf-8 -*-
"""
Template Class for Jobs, that are run by the StudyPype
"""

import os

class Job():
    def run(self, path,_parset):
        parset = {k: v for d in _parset['parameters'] for k, v in d.items()}
        
        if not os.path.exists(path+'/.finish'):  
            if self.func(path,parset):
                open(path+'/.finish', 'w+').close()