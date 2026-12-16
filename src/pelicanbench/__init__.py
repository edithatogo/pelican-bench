"""PelicanBench public API."""

from importlib.metadata import version as distribution_version

from .models import BenchmarkTask, RunManifest, ScoreCard

__all__ = ["BenchmarkTask", "RunManifest", "ScoreCard"]
__version__: str


def __getattr__(name: str) -> str:
    if name == "__version__":
        return distribution_version("pelicanbench")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
