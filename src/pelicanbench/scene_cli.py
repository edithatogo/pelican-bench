"""Experimental scene artifact intake; no submitted code is executed here."""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Annotated

import typer

from .io import read_json, write_json
from .manifest import artifact_record
from .scenes import SceneReceipt, SceneSubmission, verify_scene_bundle

app = typer.Typer(no_args_is_help=True, help="Record and verify experimental 3D artifacts.")


def _receipt_destination(bundle: Path, destination: Path | None) -> None:
    if destination is not None and destination.resolve().is_relative_to(bundle.resolve()):
        raise typer.BadParameter("receipt must be outside the immutable bundle")


def _emit_receipt(receipt: SceneReceipt, destination: Path | None) -> None:
    if destination is not None:
        write_json(destination, receipt.model_dump(mode="json"))
    typer.echo(receipt.model_dump_json(indent=2))
    if not receipt.valid:
        raise typer.Exit(1)


@app.command("verify")
def verify(
    bundle: Annotated[Path, typer.Option(help="Directory containing a sealed scene bundle.")],
    receipt: Annotated[
        Path | None, typer.Option(help="Write a receipt outside the bundle.")
    ] = None,
) -> None:
    """Check integrity, bounded GLB intake, and validator evidence without rendering."""
    _receipt_destination(bundle, receipt)
    _emit_receipt(verify_scene_bundle(bundle), receipt)


@app.command("record")
def record(
    bundle: Annotated[Path, typer.Option(help="Existing artifact directory to seal.")],
    runtime: Annotated[Path, typer.Option(help="JSON object of exact runtime string values.")],
    condition: Annotated[str, typer.Option(help="Experimental condition identifier.")],
    attempt: Annotated[str, typer.Option(help="Unique attempt identifier, including failures.")],
    evidence: Annotated[str, typer.Option(help="reference-fixture or model-attempt.")],
    native: Annotated[str | None, typer.Option(help="Relative native scene/source path.")] = None,
    exchange: Annotated[str | None, typer.Option(help="Relative self-contained GLB path.")] = None,
    trajectory: Annotated[
        str | None, typer.Option(help="Relative recorded trajectory path.")
    ] = None,
    validator_report: Annotated[
        str | None, typer.Option(help="Relative Khronos validator envelope path.")
    ] = None,
    error: Annotated[
        str | None, typer.Option(help="Retain a failed attempt and its reason.")
    ] = None,
    receipt: Annotated[
        Path | None, typer.Option(help="Write a receipt outside the bundle.")
    ] = None,
) -> None:
    """Hash existing artifacts into a new manifest, preserving failed attempts."""
    _receipt_destination(bundle, receipt)
    manifest_path = bundle / "scene-submission.json"
    if not bundle.is_dir() or bundle.is_symlink():
        raise typer.BadParameter("bundle must be an existing directory, not a symlink")
    if manifest_path.exists() or manifest_path.is_symlink():
        raise typer.BadParameter("bundle already has a manifest; use a new attempt directory")
    try:
        paths = sorted(bundle.rglob("*"))
        if any(path.is_symlink() for path in paths):
            raise ValueError("bundle must not contain symlinks")
        records = [
            artifact_record(
                path,
                media_type={
                    ".glb": "model/gltf-binary",
                    ".blend": "application/x-blender",
                    ".mjs": "text/javascript",
                }.get(path.suffix)
                or mimetypes.guess_type(path.name)[0]
                or "application/octet-stream",
                relative_to=bundle,
            )
            for path in paths
            if path.is_file()
        ]
        submission = SceneSubmission.model_validate(
            {
                "schema_version": "0.1.0",
                "experiment_id": "pelican-four-stage/0.1",
                "condition_id": condition,
                "attempt_id": attempt,
                "attempt_status": "failed" if error is not None else "success",
                "evidence_kind": evidence,
                "runtime": read_json(runtime),
                "native_path": native,
                "exchange_path": exchange,
                "trajectory_path": trajectory,
                "validator_report_path": validator_report,
                "artifacts": records,
                "error": error,
            }
        )
    except (OSError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    write_json(manifest_path, submission.model_dump(mode="json"))
    _emit_receipt(verify_scene_bundle(bundle), receipt)


if __name__ == "__main__":
    app()
