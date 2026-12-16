"""Operational CLI boundary around the frozen benchmark command registry."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from . import __version__
from .cli import app as benchmark_app
from .event_logging import (
    DEFAULT_MAX_FILES,
    DEFAULT_RETENTION_DAYS,
    EventLogError,
    EventLogFormat,
    EventLoggingGroup,
    RetentionPolicy,
    retain_event_logs,
    summarize_event_logs,
)

app = typer.Typer(
    cls=EventLoggingGroup,
    no_args_is_help=True,
    help="PelicanBench research and evaluation CLI.",
)
# Copy the registration list, retaining the original callbacks and parameter
# contracts. Do not append operational commands to the frozen legacy app.
app.registered_commands.extend(benchmark_app.registered_commands)


def _version_option(value: bool) -> None:
    if value:
        typer.echo(f"pelicanbench {__version__}")
        raise typer.Exit()


@app.callback()
def cli_options(
    event_log_format: Annotated[
        EventLogFormat,
        typer.Option(help="Operational events on stderr: off, local text, or JSON for automation."),
    ] = EventLogFormat.OFF,
    event_log_directory: Annotated[
        Path | None,
        typer.Option(help="Dedicated private directory for JSONL event pairs (POSIX only)."),
    ] = None,
    event_log_retention_days: Annotated[
        int,
        typer.Option(min=1, max=365, help="Maximum log age on the next write or retention run."),
    ] = DEFAULT_RETENTION_DAYS,
    event_log_max_files: Annotated[
        int, typer.Option(min=1, max=1000, help="Maximum retained event files after each write.")
    ] = DEFAULT_MAX_FILES,
    version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version_option, is_eager=True, help="Show package version."
        ),
    ] = False,
) -> None:
    """Configure optional application-boundary logging before command dispatch."""


@app.command("event-log-summary")
def event_log_summary(
    directory: Annotated[
        Path, typer.Option(help="Private event log directory to validate and read.")
    ],
) -> None:
    """Summarize retained dispatch outcomes without printing identifiers or inputs."""
    try:
        summary = summarize_event_logs(directory)
    except EventLogError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from None
    typer.echo(json.dumps(summary, indent=2, sort_keys=True))


@app.command("event-log-retain")
def event_log_retain(
    directory: Annotated[Path, typer.Option(help="Private event log directory to inspect.")],
    retention_days: Annotated[int, typer.Option(min=1, max=365)] = DEFAULT_RETENTION_DAYS,
    max_files: Annotated[int, typer.Option(min=1, max=1000)] = DEFAULT_MAX_FILES,
    apply: Annotated[
        bool, typer.Option(help="Delete eligible logs; otherwise preview only.")
    ] = False,
) -> None:
    """Preview or apply bounded age/count retention to validated event logs."""
    try:
        result = retain_event_logs(
            directory, RetentionPolicy(days=retention_days, max_files=max_files), apply=apply
        )
    except EventLogError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from None
    typer.echo(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    app()
