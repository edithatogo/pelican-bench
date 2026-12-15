"""Opt this OpenEnv surface into the shared optional-runtime guard."""

from pelicanbench.optional_runtime import verify_json_runtime

JSON_RUNTIME = verify_json_runtime()

__all__ = ["JSON_RUNTIME", "verify_json_runtime"]
