"""Core tree and explicit-sweep primitives for StudyPype."""

import copy
import hashlib
import re
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Any

import yaml
from yaml.constructor import ConstructorError
from yaml.nodes import MappingNode, SequenceNode


@dataclass(frozen=True)
class Sweep:
    """Values that should fan out into separate StudyPype jobs."""

    values: tuple[Any, ...]
    labels: tuple[str, ...]

    @classmethod
    def from_sequence(cls, values: list[Any]) -> "Sweep":
        if not values:
            raise ValueError("!sweep requires at least one value.")
        return cls(values=tuple(values), labels=tuple(_format_param_value(value) for value in values))

    @classmethod
    def from_mapping(cls, values_by_label: dict[Any, Any]) -> "Sweep":
        if not values_by_label:
            raise ValueError("!sweep requires at least one mapping entry.")
        labels = tuple(_format_param_value(label) for label in values_by_label.keys())
        return cls(values=tuple(values_by_label.values()), labels=labels)


@dataclass(frozen=True)
class SweepSpec:
    path: tuple[Any, ...]
    name: str
    sweep: Sweep


class StudyPypeLoader(yaml.SafeLoader):
    """YAML loader that knows the StudyPype-specific !sweep tag."""


def _construct_sweep(loader: StudyPypeLoader, node) -> Sweep:
    if isinstance(node, SequenceNode):
        return Sweep.from_sequence(loader.construct_sequence(node, deep=True))
    if isinstance(node, MappingNode):
        return Sweep.from_mapping(loader.construct_mapping(node, deep=True))

    raise ConstructorError(
        None,
        None,
        "!sweep must annotate a YAML sequence or mapping.",
        node.start_mark,
    )


StudyPypeLoader.add_constructor("!sweep", _construct_sweep)


def load_yaml(stream) -> dict[str, Any]:
    """Load a StudyPype YAML document, including !sweep markers."""

    return yaml.load(stream, Loader=StudyPypeLoader)


def load_yaml_file(path: str | Path) -> dict[str, Any]:
    """Load a StudyPype YAML file, including !sweep markers."""

    with Path(path).open("r", encoding="utf-8") as handle:
        return load_yaml(handle)


def _collect_parameter_sweeps(parameters) -> list[SweepSpec]:
    sweep_specs: list[SweepSpec] = []

    for parameter_index, parameter in enumerate(parameters or []):
        if not isinstance(parameter, dict) or len(parameter) != 1:
            raise ValueError("Each StudyPype parameter entry must be a mapping with exactly one key.")

        key, value = next(iter(parameter.items()))
        for path, sweep in _collect_sweeps(value):
            full_path = (parameter_index, key, *path)
            sweep_name = ".".join(str(item) for item in (key, *path))
            sweep_specs.append(SweepSpec(path=full_path, name=sweep_name, sweep=sweep))

    return sweep_specs


def _collect_sweeps(value, path=()) -> list[tuple[tuple[Any, ...], Sweep]]:
    if isinstance(value, Sweep):
        return [(path, value)]

    if isinstance(value, dict):
        sweep_specs = []
        for key, child in value.items():
            sweep_specs.extend(_collect_sweeps(child, (*path, key)))
        return sweep_specs

    if isinstance(value, list):
        sweep_specs = []
        for index, child in enumerate(value):
            sweep_specs.extend(_collect_sweeps(child, (*path, index)))
        return sweep_specs

    return []


def _set_parameter_path(parameters, path: tuple[Any, ...], value) -> None:
    parameter_index, key, *nested_path = path
    if not nested_path:
        parameters[parameter_index][key] = value
        return

    target = parameters[parameter_index][key]
    for path_element in nested_path[:-1]:
        target = target[path_element]
    target[nested_path[-1]] = value


def _format_param_value(value):
    text = str(value)
    original = text

    if "/" in text or "\\" in text:
        parts = [part for part in re.split(r"[\\/]+", text) if part]
        if len(parts) >= 3:
            text = "__".join(parts[-3:])

    text = re.sub(r"[^A-Za-z0-9_.-]+", "-", text)
    text = text.strip("-_.")

    if len(text) > 80:
        digest = hashlib.sha1(original.encode("utf-8")).hexdigest()[:8]
        text = f"{text[:70]}_{digest}"

    return text or "value"


def _parameter_suffix(parameters):
    return "_".join(
        f"{key}{_format_param_value(value)}"
        for key, value in parameters.items()
    )


def _dependency_list(dependency):
    if not dependency:
        return []
    if isinstance(dependency, list):
        return dependency
    return [dependency]


def _dependency_base_name(dependency):
    if isinstance(dependency, str) and dependency.endswith("*"):
        return dependency[:-1]
    return dependency


def _is_aggregate_dependency(dependency):
    return isinstance(dependency, str) and dependency.endswith("*")


def _is_fan_in_node(node):
    return any(
        _is_aggregate_dependency(dependency)
        for dependency in _dependency_list(node.data.get('dependency'))
    )


def _clone_subtree(node):
    """Clone a node and its descendants without sharing child objects."""

    cloned = Node(node.ident, copy.deepcopy(node.data))
    for child in node.children:
        if _is_fan_in_node(child):
            continue
        cloned.addNode(_clone_subtree(child))
    return cloned


def _clone_subtree_including_fan_in(node):
    cloned = Node(node.ident, copy.deepcopy(node.data))
    for child in node.children:
        cloned.addNode(_clone_subtree_including_fan_in(child))
    return cloned


def _collect_fan_in_nodes(node):
    fan_in_nodes = []
    for child in node.children:
        if _is_fan_in_node(child):
            fan_in_nodes.append(child)
        fan_in_nodes.extend(_collect_fan_in_nodes(child))
    return fan_in_nodes


class Node():
    def __init__(self, ident, data):
        self.ident = ident
        self.data = data
        self.children = []
        self.parents = []

    def addParent(self, parent_node):
        """Add a parent node to this node."""

        if parent_node not in self.parents:
            self.parents.append(parent_node)

    def addNode(self, obj):
        """Add a child node and link back to this node as a parent."""

        self.children.append(obj)
        obj.addParent(self)

    def deleteChild(self, ident):
        """Remove a child node by its identifier."""

        for child in self.children:
            if child.ident == ident:
                self.children.remove(child)

    def expand_child_sweeps(self):
        """Expand child nodes that contain explicit !sweep markers."""

        new_children = []

        for child in self.children:
            sweep_specs = _collect_parameter_sweeps(child.data.get("parameters", []))

            if sweep_specs:
                fan_in_nodes = _collect_fan_in_nodes(child)
                group_data = copy.deepcopy(child.data)
                group_data["group"] = True
                group_data.pop("script", None)

                group_node = Node(child.ident, group_data)
                group_node.parents = [self]

                sweep_values = [tuple(zip(spec.sweep.labels, spec.sweep.values)) for spec in sweep_specs]
                for combo in product(*sweep_values):
                    new_data = copy.deepcopy(child.data)
                    new_parameters = copy.deepcopy(new_data.get("parameters", []))
                    suffix_values = {}

                    for spec, (label, selected_value) in zip(sweep_specs, combo, strict=True):
                        _set_parameter_path(new_parameters, spec.path, selected_value)
                        suffix_values[spec.name] = label

                    new_data["parameters"] = new_parameters
                    new_node = Node(_parameter_suffix(suffix_values), new_data)
                    for grandchild in child.children:
                        if _is_fan_in_node(grandchild):
                            continue
                        new_node.addNode(_clone_subtree(grandchild))
                    group_node.addNode(new_node)

                for fan_in_node in fan_in_nodes:
                    group_node.addNode(_clone_subtree_including_fan_in(fan_in_node))

                new_children.append(group_node)
            else:
                new_children.append(child)

        self.children = new_children

        for child in self.children:
            child.expand_child_sweeps()

    def expand_sweeps(self):
        """Expand all explicit !sweep markers below this node."""

        self.expand_child_sweeps()

    def getLocation(self, root):
        """Compute path by traversing the tree from root."""

        path = ''
        if self in list(root):
            path += root.ident + '/'

            for c in root.children:
                if self in list(c):
                    path += self.getLocation(c)

        return path

    def __iter__(self):
        """Iterate over the node and its children."""

        yield self
        for child in self.children:
            for item in child:
                yield item

    def __len__(self):
        """Get the number of nodes including children and descendants."""

        nodes = []
        for child in self.children:
            nodes.append(child)
        for child in self.children:
            if list(child) != []:
                nodes.extend(list(child))
        return len(nodes)

    def __str__(self):
        """Return a string representation of the node with its children and parents."""

        _str = self.ident + '\n'
        _str += self.getLocation(self) + '\n'
        _str += '       '
        _str += str(self.data) + '\n'
        _str += 'Children: ' + ', '.join(c.ident for c in self.children) + '\n'
        _str += 'Parents: ' + ', '.join(p.ident for p in self.parents) + '\n'
        return _str


class Tree(Node):
    def __init__(self, ident):
        self.ident = ident
        self.children = []
        self._yaml_content = None
        self.nodes_by_name = {}
        self.nodes_by_name_all = {}

    def createfromYAML(self, yaml_content):
        self._yaml_content = yaml_content

        for jobdict in yaml_content.get('study').get('jobs'):
            jobname = list(jobdict.keys())[0]
            parent = jobdict[jobname].get('dependency')

            node = Node(jobname, jobdict[jobname])
            self.nodes_by_name[jobname] = node
            self.nodes_by_name_all.setdefault(jobname, []).append(node)

            if not parent:
                self.addNode(node)

        for jobdict in yaml_content.get('study').get('jobs'):
            jobname = list(jobdict.keys())[0]
            parent = jobdict[jobname].get('dependency')

            if parent:
                parent_node = self._layout_parent(parent)
                if parent_node is not None:
                    parent_node.addNode(self.nodes_by_name[jobname])
                else:
                    print(f"Warning: Dependency '{parent}' not found for job '{jobname}'")

    def expand_sweeps(self):
        super().expand_sweeps()
        self.rebuild_node_index()

    def rebuild_node_index(self):
        self.nodes_by_name = {}
        self.nodes_by_name_all = {}
        for node in self:
            if node.ident not in self.nodes_by_name:
                self.nodes_by_name[node.ident] = node
            self.nodes_by_name_all.setdefault(node.ident, []).append(node)

    def _layout_parent(self, dependency):
        if isinstance(dependency, list):
            dependency_nodes = [
                self.nodes_by_name[_dependency_base_name(name)]
                for name in dependency
                if _dependency_base_name(name) in self.nodes_by_name
            ]
            if not dependency_nodes:
                return None
            if len(dependency_nodes) == 1:
                return dependency_nodes[0]
            return self._nearest_common_parent(dependency_nodes)

        return self.nodes_by_name.get(_dependency_base_name(dependency))

    def _nearest_common_parent(self, nodes):
        first_chain = self._ancestor_chain(nodes[0])
        other_chains = [self._ancestor_chain(node) for node in nodes[1:]]

        for candidate in first_chain:
            if all(candidate in chain for chain in other_chains):
                return candidate

        return None

    def _ancestor_chain(self, node):
        chain = [node]
        while getattr(node, 'parents', []):
            node = node.parents[0]
            chain.append(node)
        return chain

    def searchNode(self, name):
        pathlist = []
        for job in self:
            teststring = job.getLocation(self)
            if teststring.endswith(name + '/'):
                pathlist.append(teststring)
        return pathlist

    def getNode(self, path):
        for node in self:
            if path + '/' == node.getLocation(self):
                return node
        print("Didn't find any node")
        return None

    def savetotxt(self, filename):
        import os
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, "w") as file:
            file.write(str(self))

    def __iter__(self):
        for child in self.children:
            for item in child:
                yield item

    def __str__(self):
        _str = 'Tree Size: ' + str(len(self)) + '\n'
        _str += 'Nodes with Parameters:\n\n'
        for node in list(self):
            _str += node.getLocation(self) + '\n'
            _str += '       ' + str(node.data) + '\n\n'
        return _str
