#!/usr/bin/env python3
"""Self-tests: each checker must accept a good input and reject a seeded-bad one.

Runs every suite: python3 -I scripts/ci/test_checkers.py

`npm test` and signoff/attest/item10.inventory.json invoke this entry point.
It loads the suites that check_local.sh registers for individual CI groups.
"""

import importlib
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I drops this directory from sys.path.


def load_tests(loader, standard_tests, pattern):
    paths = subprocess.check_output(
        [HERE / "check_local.sh", "list-checker-suites"], text=True
    )
    suite = unittest.TestSuite()
    for path in paths.splitlines():
        module_path = Path(path).relative_to("scripts/ci").with_suffix("")
        module = importlib.import_module(".".join(module_path.parts))
        suite.addTests(loader.loadTestsFromModule(module))
    return suite


if __name__ == "__main__":
    unittest.main(verbosity=2)
