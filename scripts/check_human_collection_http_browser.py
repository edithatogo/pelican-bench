#!/usr/bin/env python3
"""Drive the local synthetic collection UI with Chromium and keyboard controls."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess  # nosec B404 - fixed-argv local qualification subprocess, never a shell.
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page, Route, expect, sync_playwright
from qualification_checks import require as _require

ROOT = Path(__file__).resolve().parents[1]


def reach(page: Page, target: Locator, *, key: str = "Tab") -> None:
    """Use actual sequential navigation, including when the app already focused a control."""
    for _ in range(60):
        page.keyboard.press(key)
        if target.evaluate("element => element === document.activeElement"):
            expect(target).to_be_in_viewport(ratio=1)
            _require(
                target.evaluate("""element => {
                    const style = getComputedStyle(element);
                    return element.matches(':focus-visible') && style.outlineStyle !== 'none'
                        && parseFloat(style.outlineWidth) >= 2;
                }""")
            )
            return
    raise AssertionError(f"Control is not reachable with {key}")


def check_accessibility(page: Page) -> None:
    """Check the current synthetic view; this is not native AT or WCAG qualification."""
    expect(page.locator("button:disabled")).to_have_count(0)
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.get_by_role("main")).to_have_count(1)
    expect(page.get_by_role("heading", level=1)).to_have_count(1)
    expect(page.locator("#status")).to_have_attribute("role", "status")
    expect(page.locator("#status")).to_have_attribute("aria-live", "polite")
    expect(page.locator("#error")).to_have_attribute("role", "alert")
    for section in page.locator("section:visible").all():
        heading_id = section.get_attribute("aria-labelledby")
        _require(heading_id)
        heading = section.locator(f"#{heading_id}")
        expect(heading).to_be_visible()
        _require(heading.inner_text().strip())
    controls = page.locator("input:visible, textarea:visible, select:visible, button:visible")
    _require(controls.count() > 0)
    for control in controls.all():
        label = control.evaluate("""element => element.tagName === 'BUTTON'
            ? element.innerText : Array.from(element.labels || [], label => label.innerText).join(' ')
        """)
        label = " ".join(label.split())
        _require(label)
        expect(control).to_have_accessible_name(label)
    for index, image in enumerate(page.locator("#images img").all()):
        expect(image).to_have_accessible_name(f"Study image {'A' if index == 0 else 'B'}")
        _require(image.evaluate("element => element.complete && element.naturalWidth > 0"))

    page.set_viewport_size({"width": 320, "height": 720})
    _require(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
    # Exercise every visible control in both directions at the small viewport.
    # The test never calls focus(), clicks, or adds tabindex to reach a control.
    for key, indexes in (
        ("Tab", range(controls.count())),
        ("Shift+Tab", reversed(range(controls.count()))),
    ):
        for index in indexes:
            reach(page, controls.nth(index), key=key)
    page.set_viewport_size({"width": 960, "height": 800})
    for property_name, value in (("fontSize", "200%"), ("zoom", "2")):
        page.evaluate(
            "([name, value]) => { document.documentElement.style[name] = value; }",
            [property_name, value],
        )
        try:
            _require(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
        finally:
            page.evaluate("name => { document.documentElement.style[name] = ''; }", property_name)
    _require(page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"))
    _require(
        controls.evaluate_all("""elements => elements.every(element => {
        const style = getComputedStyle(element);
        return style.transitionDuration === '0s' && style.animationName === 'none'
            && style.scrollBehavior === 'auto';
    })""")
    )


def main() -> None:
    if not __debug__:
        raise RuntimeError("qualification assertions require normal, unoptimized Python")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-python", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.absolute()
    if output.exists():
        raise ValueError("browser evidence directory must be new")
    # The operator explicitly selects the interpreter; the script and argument shape are fixed.
    process = subprocess.Popen(  # nosec B603 - trusted local executable; fixed argv, no shell.
        [
            str(args.app_python.absolute()),
            str(ROOT / "scripts/qualify_human_collection_http_v2.py"),
            "--output",
            str(output),
            "--enable-synthetic-loopback",
            "--serve-for-browser",
        ],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    receipt = {
        "schema_version": "pelicanbench.human-http-browser.v2",
        "passed": False,
        "evidence_level": "E2",
        "synthetic_only": True,
        "real_participants": 0,
        "model_calls": 0,
        "collection_authorized": False,
        "production_qualified": False,
        "native_assistive_technology_qualified": False,
        "native_browser_zoom_qualified": False,
        "wcag_conformance_claimed": False,
        "accessibility_views": [],
        "stage_checks": {},
        "checks": [],
    }
    try:
        handoff = output / "private-browser-handoff.json"
        deadline = time.monotonic() + 15
        while not handoff.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        if not handoff.exists():
            raise RuntimeError("synthetic browser server did not become ready")
        config = json.loads(handoff.read_text())
        handoff.unlink()
        origin, invitation = config["origin"], config["invitation"]
        requests, page_errors = [], []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=str(args.browser), headless=True, args=["--no-sandbox"]
            )
            context = browser.new_context(
                viewport={"width": 960, "height": 800}, reduced_motion="reduce"
            )
            # Empty permission override denies clipboard access in this isolated context.
            context.grant_permissions([], origin=origin)
            page = context.new_page()
            page.on("request", lambda request: requests.append(request.url))
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(origin, wait_until="networkidle")
            _require(page.locator("#assignment-section").is_hidden())
            check_accessibility(page)
            receipt["accessibility_views"].append("invitation")
            reach(page, page.locator("#invitation-code"))
            page.keyboard.type(invitation)
            page.keyboard.press("Enter")
            page.locator("#consent-section").wait_for(state="visible")
            _require(not page.locator("#consent-accepted").is_checked())
            _require(page.locator("#assignment-section").is_hidden())
            check_accessibility(page)
            receipt["accessibility_views"].append("consent")
            reach(page, page.locator("#consent-accepted"))
            page.keyboard.press("Space")
            page.keyboard.press("Tab")
            page.keyboard.press("Enter")
            page.locator("#assignment-section").wait_for(state="visible")
            withdrawal = page.locator("#withdrawal-record").input_value()
            _require(len(withdrawal) >= 32)
            _require(page.locator("#task-prompt").is_hidden())
            receipt["checks"].append("keyboard-invitation-and-explicit-consent")
            receipt["checks"].append("initial-prompt-undisclosed")

            second = browser.new_context()
            other = second.new_page()
            other.goto(origin, wait_until="networkidle")
            _require(other.locator("#assignment-section").is_hidden())
            _require(other.locator("#withdrawal-record").input_value() == "")
            second.close()
            receipt["checks"].append("fresh-browser-context-has-no-session")

            # Exercise the native select-and-copy fallback without writing a clipboard.
            _require(
                page.evaluate(
                    "navigator.permissions.query({name: 'clipboard-write'}).then(p => p.state)"
                )
                == "denied"
            )
            reach(page, page.locator("#copy-code"))
            page.keyboard.press("Enter")
            expect(page.locator("#status")).to_contain_text("The code is selected.")
            _require(
                page.locator("#withdrawal-record").evaluate(
                    "element => element === document.activeElement && element.selectionStart === 0"
                    " && element.selectionEnd === element.value.length"
                )
            )
            receipt["checks"].append("keyboard-copy-fallback-selects-withdrawal-code")
            failed_media: list[str] = []

            def fail_next_media(route: Route) -> None:
                failed_media.append(urlsplit(route.request.url).path)
                route.fulfill(
                    status=503,
                    content_type="application/json",
                    body='{"error":"synthetic-media-failure"}',
                )

            stages = 0
            for _ in range(30):
                if page.locator("#assignment-section").is_hidden():
                    break
                fields = page.locator(
                    "#response-fields textarea, #response-fields input, #response-fields select"
                )
                _require(fields.count() > 0)
                stage = next(
                    name
                    for name, first_field in (
                        ("blind-recognition", "animal_open_text"),
                        ("prompt-aware-criteria", "animal_defects"),
                        ("pairwise-preference", "pairwise_winner"),
                    )
                    if page.locator(f"#{first_field}").count()
                )
                check_accessibility(page)
                receipt["accessibility_views"].append(f"{stage}-{stages + 1}")
                receipt["stage_checks"][stage] = receipt["stage_checks"].get(stage, 0) + 1
                for index in range(fields.count()):
                    field = fields.nth(index)
                    _require(field.input_value() == "")
                    reach(page, field)
                    tag = field.evaluate("element => element.tagName.toLowerCase()")
                    if tag == "select":
                        page.keyboard.press("End")
                        _require(field.input_value() == "tie")
                    elif field.get_attribute("type") == "number":
                        page.keyboard.type("4" if field.get_attribute("max") == "5" else "80")
                    else:
                        page.keyboard.type("fictional exercise answer")
                if stages == 0:
                    # Fail the image for the next blind assignment after the first
                    # populated response has locked. The failed view must never
                    # acquire those old answers or become submittable.
                    page.route("**/api/assignments/*/media/*", fail_next_media, times=1)
                reach(page, page.locator("#submit-response"))
                page.keyboard.press("Enter")
                expect(page.locator("#submit-response")).to_be_enabled()
                if stages == 0:
                    expect(page.locator("#error")).to_be_visible()
                    _require(len(failed_media) == 1)
                    _require(page.locator("#assignment-section").is_hidden())
                    _require(fields.count() == 0)
                    _require(page.locator("#images img").count() == 0)
                    submitted_paths = [
                        urlsplit(url).path
                        for url in requests
                        if urlsplit(url).path.endswith("/responses")
                    ]
                    _require(len(submitted_paths) == 1)
                    _require(
                        submitted_paths[0].removesuffix("/responses")
                        != failed_media[0].split("/media/", 1)[0]
                    )
                    # Exercise the submit handler even though the form is hidden;
                    # its state guard must reject the now-unavailable assignment.
                    page.locator("#response-form").dispatch_event("submit")
                    expect(page.locator("#error")).to_contain_text("Load an available task first.")
                    _require(
                        [
                            urlsplit(url).path
                            for url in requests
                            if urlsplit(url).path.endswith("/responses")
                        ]
                        == submitted_paths
                    )
                    check_accessibility(page)
                    receipt["accessibility_views"].append("unavailable-task-recovery")
                    reach(page, page.locator("#next-assignment"))
                    page.keyboard.press("Enter")
                    expect(page.locator("#assignment-section")).to_be_visible()
                    expect(page.locator("#submit-response")).to_be_enabled()
                    _require(page.locator("#task-prompt").is_hidden())
                    _require(
                        "before reading its prompt"
                        in page.locator("#stage-instructions").inner_text()
                    )
                    _require(
                        all(
                            fields.nth(index).input_value() == "" for index in range(fields.count())
                        )
                    )
                    receipt["injected_media_failures"] = len(failed_media)
                    receipt["checks"].append(
                        "failed-next-media-cannot-submit-stale-answers-and-reloads-empty"
                    )
                _require(page.locator("#error").is_hidden())
                stages += 1
            _require(page.locator("#assignment-section").is_hidden())
            _require(
                "All assigned fictional responses are locked"
                in page.locator("#status").inner_text()
            )
            _require(stages > 0)
            _require(
                set(receipt["stage_checks"])
                == {"blind-recognition", "prompt-aware-criteria", "pairwise-preference"}
            )
            check_accessibility(page)
            receipt["accessibility_views"].append("completed-responses")
            receipt["synthetic_stage_submissions"] = stages
            receipt["checks"].append("all-stages-submitted-with-keyboard-and-empty-defaults")
            _require(
                page.evaluate("[localStorage.length, sessionStorage.length, document.cookie]")
                == [0, 0, ""]
            )
            _require(context.cookies() == [])
            _require(
                all(
                    urlsplit(url).netloc == urlsplit(origin).netloc
                    or url.startswith("blob:" + origin)
                    for url in requests
                )
            )
            _require(all(withdrawal not in url and invitation not in url for url in requests))
            receipt["checks"].append("no-cookies-web-storage-remote-requests-or-URL-capabilities")

            page.reload(wait_until="networkidle")
            _require(page.locator("#assignment-section").is_hidden())
            _require(page.locator("#withdrawal-record").input_value() == "")
            receipt["checks"].append("reload-forgets-browser-codes")
            check_accessibility(page)
            receipt["accessibility_views"].append("saved-code-withdrawal")
            reach(page, page.locator("#withdrawal-code"))
            page.keyboard.type(withdrawal)
            page.keyboard.press("Tab")
            page.keyboard.press("Space")
            page.keyboard.press("Tab")
            page.keyboard.press("Enter")
            expect(page.locator("#status")).to_contain_text("Withdrawal completed:")
            _require(f"{stages} fictional responses erased" in page.locator("#status").inner_text())
            _require(page.locator("#withdrawal-code").input_value() == "")
            check_accessibility(page)
            receipt["accessibility_views"].append("withdrawn")
            reach(page, page.locator("#forget-page"))
            page.keyboard.press("Enter")
            expect(page.locator("#invitation-code")).to_be_focused()
            receipt["checks"].extend(
                [
                    "all-visible-controls-labelled-and-tab-reachable-in-both-directions",
                    "visible-keyboard-focus-at-320-pixels",
                    "per-view-reflow-200-percent-text-and-CSS-zoom-reduced-motion",
                    "section-headings-live-regions-and-neutral-image-names",
                    "keyboard-forget-returns-to-invitation",
                ]
            )
            receipt["checks"].append("saved-code-withdrawal-after-reload-clears-active-store")
            _require(page_errors == [])
            receipt["javascript_errors"] = len(page_errors)
            receipt["network_request_count"] = len(requests)
            receipt["browser_version"] = browser.version
            context.close()
            browser.close()
        receipt["passed"] = True
    except Exception as error:
        receipt["error_type"] = type(error).__name__
        receipt["error"] = str(error)[:1000]
    finally:
        if output.exists():
            (output / "stop").write_text("stop\n")
        try:
            _, stderr = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            process.terminate()
            _, stderr = process.communicate(timeout=10)
        receipt["server_exit_code"] = process.returncode
        receipt["server_error_bytes"] = len(stderr or b"")
        if process.returncode != 0:
            receipt["passed"] = False
        receipt["source_files"] = [
            {
                "path": path,
                "sha256": "sha256:" + hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
            }
            for path in (
                "src/pelicanbench/human_collection_http_v2.py",
                "src/pelicanbench/human_collection_v2.py",
                "hf/human-calibration/collection-v2/index.html",
                "hf/human-calibration/collection-v2/app.js",
                "hf/human-calibration/collection-v2/style.css",
                "scripts/qualify_human_collection_http_v2.py",
                "scripts/check_human_collection_http_browser.py",
                "scripts/qualification_checks.py",
            )
        ]
        if output.exists():
            (output / "browser-receipt.json").write_text(
                json.dumps(receipt, indent=2, sort_keys=True) + "\n"
            )
    print(
        json.dumps(
            {
                "passed": receipt["passed"],
                "receipt": str(output / "browser-receipt.json"),
                "checks": receipt["checks"],
                "error": receipt.get("error"),
            }
        )
    )
    raise SystemExit(0 if receipt["passed"] else 1)


if __name__ == "__main__":
    main()
