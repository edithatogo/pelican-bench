from __future__ import annotations

import re
import runpy
import shutil
import subprocess
import time
from pathlib import Path

import pytest
from defusedxml import ElementTree

from pelicanbench.io import content_hash, file_hash, read_json
from pelicanbench.svg import inspect_svg


@pytest.mark.parametrize(
    "element", ['<g id="rider" ', '<circle id="rear-wheel"', '<circle id="front-wheel"']
)
def test_svg_animation_rejects_missing_or_ambiguous_source_structure(
    root: Path, monkeypatch: pytest.MonkeyPatch, element: str
) -> None:
    module = runpy.run_path(str(root / "scripts/build_cycling_svg_animation.py"))
    static = runpy.run_path(str(root / "scripts/build_cycling_svg_fixtures.py"))
    source = static["context_svg"]("beach-footpath")
    tag_match = re.search(re.escape(element) + r"[^>]*>", source)
    assert tag_match is not None
    tag = tag_match.group()
    for altered in (
        source.replace(element, element.replace('id="', 'id="missing-')),
        source.replace(tag, tag + tag, 1),
    ):
        monkeypatch.setattr(
            runpy, "run_path", lambda _path, text=altered: {"context_svg": lambda _: text}
        )
        with pytest.raises(ValueError, match="exactly one"):
            module["animated_svg"]("beach-footpath")


def test_svg_animation_freezes_four_distinct_original_sources(root: Path, tmp_path: Path) -> None:
    module = runpy.run_path(str(root / "scripts/build_cycling_svg_animation.py"))
    static = runpy.run_path(str(root / "scripts/build_cycling_svg_fixtures.py"))
    output = tmp_path / "animation"
    attempts = module["freeze"](output)
    assert len(attempts) == 4
    assert all(attempt["status"] == "not-started" for attempt in attempts)
    assert not list(output.rglob("*.png"))
    sources = set()
    namespace = {"s": "http://www.w3.org/2000/svg"}
    for attempt in attempts:
        scenario = attempt["scenario_id"]
        bundle = output / scenario
        source = (bundle / "animation.svg").read_text()
        parent = (bundle / "parent-static.svg").read_text()
        assert (source, parent) == module["animated_svg"](scenario)
        assert parent == static["context_svg"](scenario)
        # The supplemental capture must not weaken canonical static SVG intake.
        assert not inspect_svg(source).valid
        tree = ElementTree.fromstring(source)
        assert tree.attrib == {"width": "512", "height": "512", "viewBox": "0 0 800 800"}
        setting = tree.find("s:g[@id='setting']", namespace)
        assert setting is not None and not setting.findall(".//s:animateTransform", namespace)
        animations = tree.findall(".//s:animateTransform", namespace)
        assert len(animations) == 3
        assert sorted(animation.attrib["type"] for animation in animations) == [
            "rotate",
            "rotate",
            "translate",
        ]
        assert all(animation.attrib["dur"] == "4s" for animation in animations)
        declaration = read_json(bundle / "declaration.json")
        assert declaration["source_sha256"] == file_hash(bundle / "animation.svg")
        assert declaration["parent_static_sha256"] == file_hash(bundle / "parent-static.svg")
        assert declaration["profile_sha256"] == content_hash(declaration["profile"])
        assert declaration["model_calls"] == 0
        assert declaration["condition_id"] == "svg-video"
        assert not declaration["included_in_primary_count"]
        assert not declaration["penpot_animation_qualified"]
        assert not declaration["independent_creation"]
        assert not declaration["semantics_assessed"]
        assert not declaration["physics_assessed"]
        sources.add(declaration["source_sha256"])
    assert len(sources) == 4
    with pytest.raises(ValueError, match="fresh directory"):
        module["freeze"](output)
    with pytest.raises(ValueError, match="unknown cycling scenario"):
        module["animated_svg"]("unknown")


def test_svg_animation_rejects_changed_source_before_browser(root: Path, tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is required for the separate SVG capture contract")
    module = runpy.run_path(str(root / "scripts/build_cycling_svg_animation.py"))
    output = tmp_path / "animation"
    module["freeze"](output)
    bundle = output / "beach-footpath"
    source = bundle / "animation.svg"
    source.write_text(source.read_text().replace('dur="4s"', 'dur="3s"', 1))
    result = subprocess.run(
        [node, str(module["CAPTURE"]), "--trusted-fixture", "--bundle", str(bundle)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode != 0
    assert "Frozen SVG hash mismatch" in result.stderr
    assert not (bundle / "frames").exists()


def test_svg_animation_node_timeline_contract(root: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is required for the separate SVG capture contract")
    subprocess.run(
        [node, "--test", str(root / "web/scene-renderer/svg-animation-test.mjs")],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_svg_animation_retains_all_failed_attempts(root: Path, tmp_path: Path) -> None:
    module = runpy.run_path(str(root / "scripts/build_cycling_svg_animation.py"))
    seen = []

    def failing_capture(bundle: Path, node: str, log: Path) -> int:
        seen.append(bundle.name)
        log.write_text("retained failure\n")
        return 1

    module["run"].__globals__["_capture"] = failing_capture
    output = tmp_path / "failed-reference"
    result = module["run"](output)
    assert len(seen) == 4
    assert not result["passed"]
    assert all(attempt["status"] == "failed" for attempt in result["attempts"])
    assert result["replay"]["status"] == "not-started"
    assert read_json(output / "pilot-receipt.json") == result
    for scenario in seen:
        assert (output / scenario / "capture.txt").read_text() == "retained failure\n"


def test_svg_capture_kills_child_after_successful_leader_exit(root: Path, tmp_path: Path) -> None:
    module = runpy.run_path(str(root / "scripts/build_cycling_svg_animation.py"))
    node = tmp_path / "fake-node"
    node.write_text(
        "#!/usr/bin/env python3\n"
        "import subprocess, sys\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
        "print(child.pid, flush=True)\n"
    )
    node.chmod(0o755)
    log = tmp_path / "capture.txt"
    assert module["_capture"](tmp_path, str(node), log) == 0
    child_pid = int(log.read_text())
    status = Path(f"/proc/{child_pid}/stat")
    for _ in range(100):
        if not status.exists() or status.read_text().split()[2] in {"Z", "X"}:
            break
        time.sleep(0.01)
    else:
        pytest.fail("capture descendant survived its successful leader")
