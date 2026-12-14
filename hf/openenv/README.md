# PelicanBench OpenEnv Space

Deployment surface for the reset/step/state environment after dependency and base-image digests are pinned. The canonical semantics remain in the package, not the Space wrapper.

This is an ineligible transport placeholder. `app.py` exposes a Python object but
does not start a supported Space server. The publishing script rejects this target
before authentication; it must not be created as a Gradio or static Space merely
because those SDKs are available. A real transport, reviewed runtime configuration
and execution evidence are required before deployment.
