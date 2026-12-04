import tempfile
import unittest
from pathlib import Path
from orchestrator import Scheduler, Task
from run_demo import LocalWorker, plan

class Failing:
    def execute(self, task, workspace, attempt):
        return {"verified": False}

class SchedulerTests(unittest.TestCase):
    def test_real_sample_and_retry(self):
        with tempfile.TemporaryDirectory() as d:
            r=Scheduler(plan(),LocalWorker(),Path(d)).run()
            self.assertTrue(r["success"])
            self.assertEqual(r["attempts"]["validate"],2)
            self.assertEqual(r["evidence"]["validate"]["tests_passed"],3)
    def test_failed_evidence_blocks_dependents(self):
        with tempfile.TemporaryDirectory() as d:
            r=Scheduler([Task("a","x",attempts=1),Task("b","x",("a",))],Failing(),Path(d)).run()
            self.assertEqual(r["states"],{"a":"failed","b":"blocked"})
    def test_cycle(self):
        with self.assertRaises(ValueError):
            Scheduler([Task("a","x",("b",)),Task("b","x",("a",))],Failing(),Path("."))
    def test_unknown_dependency(self):
        with self.assertRaises(ValueError):
            Scheduler([Task("a","x",("b",))],Failing(),Path("."))

if __name__=="__main__":
    unittest.main()
