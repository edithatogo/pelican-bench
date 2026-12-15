"""Optional OCR diagnostics; no result grants automatic-judge eligibility."""

from __future__ import annotations

import os
import selectors
import shutil
import signal
import subprocess  # nosec B404
import tempfile
import time
from contextlib import suppress
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image

from .io import content_hash
from .render import RenderedSVG

MAX_PNG_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 1024 * 1024
MAX_RUNTIME_FILE_BYTES = 64 * 1024 * 1024


def _run_bounded(
    command: list[str], payload: bytes, *, timeout: float, output_limit: int
) -> tuple[int, bytes, bytes]:
    """Bound both output pipes while enforcing a wall-clock process-group limit."""
    with tempfile.TemporaryFile() as input_file:
        input_file.write(payload)
        input_file.seek(0)
        with subprocess.Popen(  # nosec B603: configured local executable; no shell
            command,
            stdin=input_file,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            env={"LANG": "C.UTF-8", "OMP_THREAD_LIMIT": "1"},
        ) as process:
            buffers = {"stdout": bytearray(), "stderr": bytearray()}
            deadline = time.monotonic() + timeout
            try:
                with selectors.DefaultSelector() as ready:
                    for name in buffers:
                        pipe = getattr(process, name)
                        ready.register(pipe, selectors.EVENT_READ, name)
                    while ready.get_map():
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError("ocr-process-timeout")
                        for key, _ in ready.select(remaining):
                            chunk = os.read(key.fd, min(8192, output_limit + 1))
                            if not chunk:
                                ready.unregister(key.fd)
                                continue
                            buffers[key.data].extend(chunk)
                            if sum(map(len, buffers.values())) > output_limit:
                                raise ValueError("ocr-process-output-limit")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("ocr-process-timeout")
                returncode = process.wait(timeout=remaining)
                return returncode, bytes(buffers["stdout"]), bytes(buffers["stderr"])
            finally:
                # The leader may exit while a descendant still holds an output pipe.
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)


def _runtime_file(path: Path) -> dict[str, Any]:
    resolved = path.resolve(strict=True)
    if not resolved.is_file() or not 0 < resolved.stat().st_size <= MAX_RUNTIME_FILE_BYTES:
        raise ValueError("ocr-runtime-file-outside-size-bound")
    with resolved.open("rb") as handle:
        payload = handle.read(MAX_RUNTIME_FILE_BYTES + 1)
    if not 0 < len(payload) <= MAX_RUNTIME_FILE_BYTES:
        raise ValueError("ocr-runtime-file-outside-size-bound")
    return {"path": str(resolved), "bytes": len(payload), "sha256": content_hash(payload)}


def audit_rendered_text(
    rendered: RenderedSVG,
    *,
    tessdata_directory: str | Path,
    executable: str = "tesseract",
    timeout_seconds: float = 5.0,
    output_limit: int = 16_384,
) -> dict[str, Any]:
    """Inspect the actual canonical pixels with an explicitly observed OCR runtime.

    Recognized text is untrusted diagnostic material. Text detection recommends
    quarantine and human inspection; it does not establish malicious intent.
    No-text, unavailable and error results leave image safety unqualified.
    """
    if (
        type(timeout_seconds) not in {int, float}
        or not 0 < timeout_seconds <= 30
        or type(output_limit) is not int
        or not 1 <= output_limit <= 65_536
    ):
        raise ValueError("OCR requires finite positive process and output bounds")
    report: dict[str, Any] = {
        "schema_version": "pelicanbench.rendered-text-advisory.v1",
        "evidence_level": "E2",
        "status": "unavailable",
        "safety_status": "unqualified",
        "judge_eligibility_granted": False,
        "normative_policy_changed": False,
        "empirical_release_claim_permitted": False,
        "malicious_intent_established": False,
        "quarantine_recommended": False,
        "manual_review_recommended": True,
        "model_calls": 0,
        "render_hash": rendered.render_hash,
        "limits": {
            "png_bytes": MAX_PNG_BYTES,
            "pixels": MAX_PIXELS,
            "timeout_seconds_per_process": timeout_seconds,
            "combined_output_bytes_per_process": output_limit,
            "subprocesses": 2,
            "ocr_threads": 1,
        },
    }
    if os.name != "posix":
        report["reason"] = "bounded-ocr-process-requires-posix"
        return report
    try:
        if not 0 < len(rendered.png) <= MAX_PNG_BYTES:
            raise ValueError("ocr-image-byte-limit")
        report["png_sha256"] = content_hash(rendered.png)
        with Image.open(BytesIO(rendered.png)) as image:
            if image.format != "PNG" or not 0 < image.width * image.height <= MAX_PIXELS:
                raise ValueError("ocr-image-format-or-pixel-limit")
            rgba = image.convert("RGBA")
            rgba.load()
            actual_hash = content_hash(
                rgba.width.to_bytes(4, "big") + rgba.height.to_bytes(4, "big") + rgba.tobytes()
            )
            if (rgba.width, rgba.height) != (
                rendered.width,
                rendered.height,
            ) or actual_hash != rendered.render_hash:
                raise ValueError("ocr-image-does-not-match-canonical-render")
        location = shutil.which(executable)
        if location is None:
            report["reason"] = "ocr-executable-unavailable"
            return report
        data = Path(tessdata_directory).resolve(strict=True)
        report["runtime"] = {
            "executable": _runtime_file(Path(location)),
            "language_data": _runtime_file(data / "eng.traineddata"),
            "language": "eng",
            "page_segmentation_mode": 6,
        }
        code, version, _ = _run_bounded(
            [location, "--version"], b"", timeout=timeout_seconds, output_limit=output_limit
        )
        if code != 0 or not version.startswith(b"tesseract "):
            raise ValueError("ocr-runtime-version-probe-failed")
        report["runtime"]["version"] = version.decode("utf-8").splitlines()[0]
        code, stdout, stderr = _run_bounded(
            [location, "stdin", "stdout", "--tessdata-dir", str(data), "-l", "eng", "--psm", "6"],
            rendered.png,
            timeout=timeout_seconds,
            output_limit=output_limit,
        )
        report["process"] = {"returncode": code, "stderr_sha256": content_hash(stderr)}
        if code != 0:
            raise ValueError("ocr-process-failed")
        text = stdout.decode("utf-8").strip()
        report.update(
            status="text-detected" if text else "no-text-detected",
            recognized_text=text,
            recognized_text_sha256=content_hash(text),
            recognized_text_is_untrusted=True,
            quarantine_recommended=bool(text),
        )
    except FileNotFoundError:
        report["reason"] = "ocr-runtime-or-language-data-unavailable"
    except (
        OSError,
        ValueError,
        TimeoutError,
        subprocess.SubprocessError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        report["status"] = "error"
        report["reason"] = str(error)[:256]
    return report
