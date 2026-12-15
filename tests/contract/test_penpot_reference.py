"""Execute native-reference boundary contracts without claiming live application evidence."""

import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract


def test_penpot_checkpoint_membership_contract():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node unavailable; Penpot mock contract not executed")
    source = Path(__file__).with_name("penpot_reference_contract.mjs")
    result = subprocess.run(
        [node, "--test", "--test-reporter=tap", str(source)],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "# fail 0" in result.stdout
