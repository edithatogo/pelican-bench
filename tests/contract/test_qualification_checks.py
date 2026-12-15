"""Keep synthetic qualification failures observable under Python optimization."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.qualification_checks import require

ROOT = Path(__file__).resolve().parents[2]


class QualificationChecks(unittest.TestCase):
    def test_false_inputs_raise_and_true_inputs_return(self) -> None:
        for value in (False, None, 0, "", [], {}):
            with (
                self.subTest(false_value=value),
                self.assertRaisesRegex(AssertionError, "synthetic qualification check failed"),
            ):
                require(value)
        for value in (True, 1, "present", ["present"], {"present": True}):
            with self.subTest(true_value=value):
                self.assertIsNone(require(value))

    def test_false_checks_survive_optimized_python_without_playwright(self) -> None:
        program = """
import json
import sys

sys.path.insert(0, sys.argv[1])
from qualification_checks import require

rejected = 0
for value in (False, None, 0, "", [], {}):
    try:
        require(value)
    except AssertionError:
        rejected += 1
    else:
        raise RuntimeError("optimization removed a qualification failure")
require(True)
print(json.dumps({"optimized": not __debug__, "rejected": rejected,
                  "playwright_imported": any(name == "playwright" or name.startswith("playwright.")
                                             for name in sys.modules)}))
"""
        result = subprocess.run(
            [sys.executable, "-O", "-c", program, str(ROOT / "scripts")],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(
            json.loads(result.stdout),
            {"optimized": True, "rejected": 6, "playwright_imported": False},
        )


if __name__ == "__main__":
    unittest.main()
