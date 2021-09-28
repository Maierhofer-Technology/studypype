# -*- coding: utf-8 -*-
"""
This code is used to transform a study to a tree, prescribed in a yaml file

Johannes Maierhofer
August, 2021
"""
import copy
        
class Node():
    def __init__(self, ident, data):
        self.ident = ident
        self.data = data
        self.children = []
    def addNode(self,obj):
        self.children.append(copy.deepcopy(obj))

    def deleteChild(self,ident):
        for child in self.children:
            if child.ident == ident:
                self.children.remove(child)

    def dissolveChildParamLists(self): 
        for child in self.children:
            for paramEl in child.data['parameters']:
                paramKey = next(iter(paramEl))
                if type(paramEl[paramKey]) is list:
                    for i,val in enumerate(paramEl.get(paramKey)):
                        filtered_Parameterlist = [p for p in child.data['parameters'] if paramKey in p]
                        filtered_Parameterlist[0][paramKey] = val

                        _Node = Node(child.ident+str(i), child.data)
                        _Node.children.extend(copy.deepcopy(child.children))
                        _Node.dissolveChildParamLists()
                        self.addNode(_Node)
                        
                        
                    self.deleteChild(child.ident)
                    self.dissolveChildParamLists()
                    break
                    
                    
    def dissolveAllChildParamLists(self):
        self.dissolveChildParamLists()
        for child in list(self):
            child.dissolveChildParamLists()
    
    def getLocation(self,root):
        _path=''
        if self in list(root):
            _path += root.ident + '/'
        
            for c in root.children: 
                if self in list(c):
                    _path += self.getLocation(c)
        
        return _path

    def __iter__(self):
        # first, yield everthing every one of the child nodes would yield.
        yield self
        for child in self.children:
            for item in child:
                yield item
                
    def __len__(self):
        _Nodes=[]
        for child in self.children:
            _Nodes.append(child)
        for child in self.children:
            if list(child) != []:
                _Nodes.extend(list(child))
        _len= len(_Nodes)
        return(_len)

class Tree(Node):
    def __init__(self,ident):
        self.ident = ident
        self.children = []
        
    def createfromYAML(self,yaml_content):
        # Fill the tree
        for jobdict in yaml_content.get('study').get('jobs'):
            jobname=list(jobdict.keys())[0]
            parent = jobdict[jobname].get('dependency')
            if not parent:
                self.addNode(Node(jobname,jobdict[jobname]))
            else:
                for child in list(self):
                    if child.ident == parent:
                        child.addNode(Node(jobname,jobdict[jobname]))
    
    def searchident(self,name):
        pathlist=[]
        for job in self:
            teststring = job.getLocation(self)
            if teststring.endswith(name+'/'):
                pathlist.append(teststring)
                
        return pathlist
    
    def savetotxt(self,filename):
        file = open(filename, "w")
        file.write(str(self))
        file.close()

    def __iter__(self):
        # yield everthing every one of the child nodes would yield.
        for child in self.children:
            for item in child:
                yield item
            
    def __str__(self):
        _str='Tree Size:' + str(len(self)) + '\n'
        _str+='Nodes with Parameters: \n'
        _str+='\n'
        for Node in list(self):    
            _str += Node.getLocation(self) + '\n'
            _str += '       '
            _str += str(Node.data) +'\n\n'
        return(_str)
    
class EvalTree(Tree):
    def __init__(self,StudyTree):
        self.study = StudyTree
        self.ident = 'Eval' + StudyTree.ident
        self.children=[]
    
    def createfromYAML(self,yaml_content):
        # Fill the tree
        for jobdict in yaml_content.get('study').get('evaluations'):
            jobname=list(jobdict.keys())[0]
            parent = jobdict[jobname].get('dependency')
            if not parent:
                self.addNode(Node(jobname,jobdict[jobname]))
            else:
                for child in list(self):
                    if child.ident == parent:
                        child.addNode(Node(jobname,jobdict[jobname]))
    