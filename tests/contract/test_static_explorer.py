"""Native artifact viewer boundaries, using the existing Python scorer as its input."""

import shutil
import subprocess

import pytest

from pelicanbench.explorer import evaluate

pytestmark = pytest.mark.contract


def test_static_viewer_accepts_canonical_scores_and_retains_failed_trials(
    root, tmp_path, valid_svg
):
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node unavailable; static explorer contract not executed")
    _, scorecard = evaluate(valid_svg)
    path = tmp_path / "scorecard.json"
    path.write_text(scorecard, encoding="utf-8")
    result = subprocess.run(
        [node, str(root / "tests/contract/static_explorer_contract.mjs"), str(path)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "STATIC_EXPLORER_CONTRACT_OK" in result.stdout


def test_static_viewer_keeps_local_data_out_of_markup_and_network(root):
    source = (root / "hf/space/explorer.mjs").read_text()
    index = (root / "hf/space/index.html").read_text()
    assert "textContent" in source
    assert all(
        sink not in source
        for sink in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "eval(",
            "fetch(",
            "XMLHttpRequest",
        )
    )
    assert "connect-src 'none'" in index
    assert "form-action 'none'" in index
    assert "script-src 'self'" in index
    assert "style-src 'self'" in index
    assert 'src="explorer.mjs"' in index
    assert 'role="alert"' in index
    assert 'scope="col"' in index
