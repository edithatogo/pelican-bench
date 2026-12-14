"""Standalone cycling-context intake, outside the frozen V1 command surface."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from .cycling import CyclingReceipt, record_cycling_bundle, verify_cycling_bundle
from .io import read_json, write_json

app = typer.Typer(no_args_is_help=True, help="Seal and verify cycling-context artifacts.")


def _destination(bundle: Path, receipt: Path | None) -> None:
    if receipt is not None and receipt.resolve().is_relative_to(bundle.resolve()):
        raise typer.BadParameter("receipt must be outside the immutable bundle")


def _emit(value: CyclingReceipt, destination: Path | None) -> None:
    if destination is not None:
        write_json(destination, value.model_dump(mode="json"))
    typer.echo(value.model_dump_json(indent=2))
    if not value.valid:
        raise typer.Exit(1)


@app.command()
def record(
    bundle: Annotated[Path, typer.Option(help="Fresh artifact directory to seal.")],
    declaration: Annotated[
        Path, typer.Option(help="CyclingSubmission JSON without its computed artifact inventory.")
    ],
    receipt: Annotated[Path | None, typer.Option(help="External receipt destination.")] = None,
) -> None:
    """Hash all files and record a successful or failed attempt without executing it."""
    _destination(bundle, receipt)
    try:
        value = record_cycling_bundle(bundle, read_json(declaration))
    except (OSError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    _emit(value, receipt)


@app.command()
def verify(
    bundle: Annotated[Path, typer.Option(help="Previously sealed cycling bundle.")],
    receipt: Annotated[Path | None, typer.Option(help="External receipt destination.")] = None,
) -> None:
    """Recheck the inventory, static artifacts and declared video evidence."""
    _destination(bundle, receipt)
    _emit(verify_cycling_bundle(bundle), receipt)


if __name__ == "__main__":
    app()
