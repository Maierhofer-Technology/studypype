import tempfile
import unittest
from pathlib import Path

import studypype as Pype


@Pype.register_job
class TestRecordingJob(Pype.Job):
    def func(self, path, parset, **kwargs):
        Path(path, "value.txt").write_text(str(parset["value"]), encoding="utf-8")
        return True


class JobRunnerTests(unittest.TestCase):
    def test_runner_executes_every_explicit_sweep_value(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            study_path = Path(temporary_directory, "RunnerStudy")
            yaml_content = Pype.load_yaml(
                f"""
study:
  name: {study_path.as_posix()}
  jobs:
    - Record:
        script: TestRecordingJob
        parameters:
          - value: !sweep [one, two]
"""
            )
            study = Pype.Tree(yaml_content["study"]["name"])
            study.createfromYAML(yaml_content)
            study.expand_sweeps()

            Pype.job_runner.run(study, job_folder=None, max_workers=1)

            self.assertEqual(Path(study_path, "Record", "valueone", "value.txt").read_text(), "one")
            self.assertEqual(Path(study_path, "Record", "valuetwo", "value.txt").read_text(), "two")


if __name__ == "__main__":
    unittest.main()
