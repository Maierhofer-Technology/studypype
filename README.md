# StudyPype

Flexible node/tree structure for study pipeline definitions.

## Overview

**StudyPype** provides a simple Python implementation for managing complex data processing pipelines using a tree and node structure. It is designed for projects that require the organization of hierarchical or dependency-driven tasks, such as scientific studies, measurement campaigns, or modular processing workflows.

Nodes can represent tasks, data transformations, or jobs, and can be connected in parent-child relationships (including multiple parents), enabling the construction of directed acyclic graphs (DAGs). The system supports features like parameter expansion (cross-product), YAML-based tree construction, and utility methods for searching, traversal, and serialization.

## Features

- **Flexible Node Structure:** Define nodes with arbitrary data and connect them to build trees or DAGs.
- **Multiple Parents:** Each node can have more than one parent, allowing for complex dependency graphs.
- **Parameter List Expansion:** Automatically generates child nodes for all combinations of parameters.
- **YAML Import:** Build tree structures directly from a YAML configuration.
- **Tree Traversal:** Easily iterate, search, and extract sub-trees.
- **Serialization:** Export tree structure and node data as text files.

## Installation

Clone the repository and install in editable mode:

```bash
git clone https://gitlab.lrz.de/jmaierhofer/studypype.git
cd studypype
pip install -e .
```

# Example Usage
Suppose you have defined your jobs and their dependencies in a YAML file. Here’s how you can use StudyPype to create and manipulate your pipeline:

(as a Python dict for demonstration)

```python
from studypype import Node, Tree
import yaml

yaml_content = {
    'study': {
        'jobs': [
            {
                'Preprocess': {
                    'dependency': None,
                    'parameters': [{'method': 'filter'}, {'cutoff': [10, 20]}]
                }
            },
            {
                'Analysis': {
                    'dependency': 'Preprocess',
                    'parameters': [{'type': 'fft'}]
                }
            }
        ]
    }
}

# Create a tree and build it from YAML
tree = Tree('StudyRoot')
tree.createfromYAML(yaml_content)

# Expand all parameter combinations for child nodes
tree.dissolveAllChildParamLists()

# Print tree structure
print(tree)

# Search for a specific node by name
paths = tree.searchNode('Analysis')
print("Paths to 'Analysis':", paths)
```

