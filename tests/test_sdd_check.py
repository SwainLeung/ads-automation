import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("sdd_check", Path(__file__).parents[1] / "scripts" / "sdd_check.py")
sdd_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdd_check)


class SddCheckTests(unittest.TestCase):
    def test_repository_has_complete_sdd_artifacts(self):
        self.assertEqual(sdd_check.main(), 0)


if __name__ == "__main__":
    unittest.main()
