#!/usr/bin/env python3
"""Check the local practice UI with Playwright and an explicit Chromium binary.

The checking interpreter needs Playwright; --app-python needs the pinned reference
UI dependencies. Only synthetic practice input is sent to the local server.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket

# Explicit local test interpreter; no shell or study input enters the command.
import subprocess  # nosec B404
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "src/pelicanbench/human_reference.py",
    "src/pelicanbench/human_study.py",
    "hf/human-calibration/reference_v2.py",
    "hf/human-calibration/reference_v2.css",
    "hf/human-calibration/requirements-reference-v2.txt",
    "benchmark/fixtures/svg/pelican-bicycle-valid.svg",
    "benchmark/fixtures/svg/pelican-bicycle-broken.svg",
)


def require(condition: bool, message: str) -> None:
    """Keep qualification checks effective even when Python runs with -O."""
    if not condition:
        raise AssertionError(message)


def exercise(browser_path: str, origin: str) -> dict:
    from playwright.sync_api import expect, sync_playwright

    checks, external = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=browser_path, headless=True, args=["--no-sandbox"]
        )
        context = browser.new_context(viewport={"width": 1280, "height": 900})

        def route_request(route):
            if route.request.url.startswith(origin + "/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        context.route("**/*", route_request)
        page = context.new_page()
        page.goto(origin, wait_until="domcontentloaded")
        stop = page.get_by_role("button", name="Stop and clear practice")
        expect(stop).to_be_visible()
        expect(page.get_by_role("textbox", name="Generation prompt")).to_have_count(0)
        expect(page.get_by_role("spinbutton").first).to_be_empty()
        page.wait_for_function("Array.from(document.images).some(x => x.naturalWidth > 0)")
        checks.append("Initial image loads; prompt is absent and no rating is preselected.")

        def reach(target):
            for _ in range(60):
                if target.evaluate("el => el === document.activeElement"):
                    return
                page.keyboard.press("Tab")
            raise AssertionError("Control not reachable by Tab")

        def type_answer(label, value):
            reach(page.get_by_label(label, exact=True))
            page.keyboard.press("ControlOrMeta+A")
            page.keyboard.insert_text(value)

        lock = page.get_by_role("button", name="Lock practice description and reveal prompt")
        reach(lock)
        require(
            float(lock.evaluate("el => parseFloat(getComputedStyle(el).outlineWidth)")) >= 2,
            "Keyboard focus outline is missing",
        )
        page.keyboard.press("Enter")
        expect(page.get_by_role("alert")).to_contain_text("Response not accepted")
        expect(page.get_by_role("textbox", name="Generation prompt")).to_have_count(0)
        checks.append(
            "Visible keyboard focus; error uses a live alert and prompt stays hidden on invalid input."
        )
        for label, value in (
            ("What animal is depicted?", "bird"),
            ("What mobile object is depicted?", "bicycle"),
            ("What is the animal doing in relation to it?", "riding"),
            ("Recognition confidence (0 to 100)", "70"),
        ):
            type_answer(label, value)
        reach(lock)
        page.keyboard.press("Enter")
        expect(page.get_by_role("textbox", name="Generation prompt")).to_have_value(
            "Generate an SVG of a pelican riding a bicycle"
        )
        expect(page.get_by_role("textbox", name="What animal is depicted?")).to_have_count(0)
        expect(page.get_by_role("checkbox")).to_be_disabled()
        checks.append("First stage locks before prompt disclosure and criterion controls.")
        for label, value in (
            ("Animal defects", "none observed"),
            ("Mobile-object defects", "unclear frame"),
            ("Interaction/contact defects", "unclear contact"),
            ("Animal rating (1 to 5)", "3"),
            ("Object rating (1 to 5)", "2"),
            ("Interaction rating (1 to 5)", "2"),
            ("Criterion confidence (0 to 100)", "60"),
        ):
            type_answer(label, value)
        reach(page.get_by_role("button", name="Lock practice criterion response"))
        page.keyboard.press("Enter")
        choose = page.get_by_role("button", name="Choose tie and finish practice")
        expect(choose).to_be_visible()
        expect(page.locator("#practice-status")).to_contain_text("stage 2 of 3")
        reach(choose)
        page.keyboard.press("Enter")
        expect(page.locator("#practice-status")).to_contain_text("Practice complete")
        checks.append("All three stages complete by keyboard; comparison starts unselected.")
        reach(stop)
        page.keyboard.press("Enter")
        expect(page.locator("#practice-status")).to_contain_text("Practice cleared")
        expect(page.get_by_role("textbox", name="What animal is depicted?")).to_be_empty()
        expect(page.get_by_role("textbox", name="Generation prompt")).to_have_count(0)
        reach(page.get_by_role("checkbox"))
        page.keyboard.press("Space")
        expect(page.get_by_role("textbox", name="Practice image description")).to_have_value(
            re.compile(r".*line drawing.*")
        )
        expect(page.locator("#practice-status")).to_contain_text("not blind recognition")
        checks.append("Stop/reset clears answers; text-supported practice is explicitly separate.")
        other = context.new_page()
        other.goto(origin, wait_until="domcontentloaded")
        expect(other.get_by_role("textbox", name="What animal is depicted?")).to_be_empty()
        expect(other.get_by_role("textbox", name="Generation prompt")).to_have_count(0)
        expect(other.get_by_role("checkbox")).not_to_be_checked()
        checks.append("Second browser session has separate empty state.")
        page.set_viewport_size({"width": 320, "height": 900})
        require(
            page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
            "Horizontal overflow at 320px",
        )
        page.set_viewport_size({"width": 1280, "height": 900})
        page.evaluate("document.documentElement.style.zoom = '2'")
        require(
            page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
            "Horizontal overflow at 200% CSS zoom",
        )
        page.emulate_media(reduced_motion="reduce")
        require(
            stop.evaluate("el => getComputedStyle(el).transitionDuration") == "0s",
            "Reduced motion is not applied",
        )
        checks.append("320px reflow, 200% CSS zoom and reduced-motion checks pass.")
        require(not external, "Unexpected external browser requests: " + repr(external))
        require(not context.cookies(), "Unexpected browser cookies")
        require(
            page.evaluate("localStorage.length + sessionStorage.length") == 0,
            "Unexpected web-storage writes",
        )
        checks.append("No external browser requests, cookies or web-storage use observed.")
        version = browser.version
        browser.close()
    return {"browser": version, "checks": checks}


def run(app_python: str, browser_path: str) -> dict:
    # Keep the venv executable path: resolving its symlink loses pyvenv.cfg discovery.
    interpreter = Path(app_python).expanduser().absolute()
    require(
        interpreter.is_file() and os.access(interpreter, os.X_OK),
        "Select an executable local Python interpreter",
    )
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.update(
        GRADIO_ANALYTICS_ENABLED="False",
        PYTHONPATH=str(ROOT / "src"),
        NO_PROXY="127.0.0.1,localhost",
        no_proxy="127.0.0.1,localhost",
    )
    with tempfile.TemporaryDirectory(prefix="pelican-practice-") as temporary:
        log = Path(temporary) / "server.log"
        with log.open("w", encoding="utf-8") as output:
            # Caller-selected local interpreter, fixed script and numeric port; no shell.
            server = subprocess.Popen(  # nosec B603
                [
                    str(interpreter),
                    "-u",
                    str(ROOT / "hf/human-calibration/reference_v2.py"),
                    "--port",
                    str(port),
                ],
                cwd=ROOT,
                env=env,
                stdout=output,
                stderr=output,
                shell=False,
            )
            try:
                local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                deadline = time.monotonic() + 45
                while time.monotonic() < deadline:
                    if server.poll() is not None:
                        raise RuntimeError("Reference UI exited: " + log.read_text())
                    try:
                        with local.open(origin + "/", timeout=1) as response:
                            if response.status == 200:
                                break
                    except urllib.error.URLError:
                        time.sleep(0.2)
                else:
                    raise RuntimeError("Reference UI did not start: " + log.read_text())
                result = exercise(browser_path, origin)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
    return {
        "schema_version": "human-reference-browser-check/1.0",
        "status": "passed",
        "evidence_level": "E2",
        **result,
        "files": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES},
        "collection_authorized": False,
        "participant_ratings_collected": 0,
        "limits": [
            "Automated technical practice checks; no participant co-design or usability result.",
            "CSS zoom and live-region checks do not substitute for native zoom or screen-reader testing.",
            "No production assignment, authentication, consent or private-store qualification.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-python", required=True)
    parser.add_argument("--browser", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.app_python, args.browser)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("HUMAN_REFERENCE_BROWSER_OK")


if __name__ == "__main__":
    main()
