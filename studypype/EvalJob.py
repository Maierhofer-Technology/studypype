# -*- coding: utf-8 -*-
"""
Template Class for Jobs, that are run by the StudyPype
"""

import os

class Job():
    
    def __init__(self, study):
        self.study = study
    
    def run(self, path,datalist,_parset):
        parset = {k: v for d in _parset['parameters'] for k, v in d.items()}
        
        if not os.path.exists(path+'/.evalfinish'):  
            if self.func(path,datalist,parset):
                open(path+'/.evalfinish', 'w+').close()