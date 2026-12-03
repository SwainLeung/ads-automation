import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "governance_selfcheck", Path(__file__).parents[1] / "scripts" / "governance_selfcheck.py"
)
selfcheck = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(selfcheck)


class GovernanceSelfcheckTests(unittest.TestCase):
    def test_repository_passes_selfcheck(self):
        self.assertEqual(selfcheck.main(), 0)


if __name__ == "__main__":
    unittest.main()
