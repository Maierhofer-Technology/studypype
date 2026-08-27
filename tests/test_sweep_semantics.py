import tempfile
import unittest
from pathlib import Path

from yaml.constructor import ConstructorError

import studypype as Pype


class SweepLoaderTests(unittest.TestCase):
    def test_plain_yaml_lists_remain_regular_values(self):
        content = Pype.load_yaml("value: [1, 2, 3]")

        self.assertEqual(content["value"], [1, 2, 3])
        self.assertIsInstance(content["value"], list)

    def test_explicit_sweep_is_loaded_as_sweep(self):
        content = Pype.load_yaml("value: !sweep [1, 2, 3]")

        self.assertIsInstance(content["value"], Pype.Sweep)
        self.assertEqual(content["value"].values, (1, 2, 3))

    def test_sweep_requires_a_sequence_or_mapping(self):
        with self.assertRaises(ConstructorError):
            Pype.load_yaml("value: !sweep 1")

    def test_load_yaml_file_supports_sweep_tags(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            yaml_path = Path(temporary_directory, "study.yaml")
            yaml_path.write_text("value: !sweep [low, high]", encoding="utf-8")

            content = Pype.load_yaml_file(yaml_path)

        self.assertEqual(content["value"].labels, ("low", "high"))


class SweepExpansionTests(unittest.TestCase):
    def test_only_explicit_sweeps_fan_out(self):
        yaml_content = Pype.load_yaml(
            """
study:
  name: results/TestStudy
  jobs:
    - Analyze:
        script: AnalyzeData
        parameters:
          - point: [0.0, 1.0, 2.0]
          - cutoff_hz: !sweep [5, 10]
"""
        )
        study = Pype.Tree(yaml_content["study"]["name"])
        study.createfromYAML(yaml_content)
        study.expand_sweeps()

        group = study.children[0]
        self.assertEqual(group.ident, "Analyze")
        self.assertTrue(group.data["group"])
        self.assertEqual([child.ident for child in group.children], ["cutoff_hz5", "cutoff_hz10"])

        for child in group.children:
            parameters = {key: value for item in child.data["parameters"] for key, value in item.items()}
            self.assertEqual(parameters["point"], [0.0, 1.0, 2.0])

    def test_independent_sweeps_form_a_cartesian_product(self):
        yaml_content = Pype.load_yaml(
            """
study:
  name: results/TestStudy
  jobs:
    - Analyze:
        script: AnalyzeData
        parameters:
          - method: !sweep [fast, accurate]
          - repetitions: !sweep [1, 2]
"""
        )
        study = Pype.Tree(yaml_content["study"]["name"])
        study.createfromYAML(yaml_content)
        study.expand_sweeps()

        self.assertEqual(len(study.children[0].children), 4)

    def test_mapping_sweep_uses_mapping_keys_as_labels(self):
        yaml_content = Pype.load_yaml(
            """
study:
  name: results/TestStudy
  jobs:
    - Analyze:
        script: AnalyzeData
        parameters:
          - solver: !sweep
              quick: {tolerance: 0.01}
              precise: {tolerance: 0.0001}
"""
        )
        study = Pype.Tree(yaml_content["study"]["name"])
        study.createfromYAML(yaml_content)
        study.expand_sweeps()

        self.assertEqual(
            [child.ident for child in study.children[0].children],
            ["solverquick", "solverprecise"],
        )


if __name__ == "__main__":
    unittest.main()
