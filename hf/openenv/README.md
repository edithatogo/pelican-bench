# Optional PelicanCanvas OpenEnv transport

This surface uses the official **OpenEnv 1.0.0** client and server with the
existing `PelicanCanvasOpenEnv` wrapper. Each connected client receives its own
`CanvasEnvironment`. The transport is implemented and can be exercised on a
loopback socket; **public Space deployment remains held**. Local functional and
dependency checks do not establish production isolation, independent reproduction,
model eligibility or a scientific result.

The optional SDK and its Gradio dependency live only in this separately locked
project. They are not installed by the canonical benchmark runner or static
explorer. The server mounts only `GET /health`, `GET /schema` and the `/ws`
session transport. It does not mount the SDK's Gradio UI, MCP endpoints, HTTP
mutation compatibility routes or documentation UI.
The outer WebSocket message allowlist is reset, step, state and close; the SDK's
MCP and validation-control messages are rejected before dispatch as well.

## Bounded behavior

| Boundary | Limit or behavior |
| --- | --- |
| Concurrent client sessions | 2, each with a fresh environment instance |
| Episodes per connection | 4 resets |
| Action attempts per episode | 32, including actions rejected by the canvas |
| Canvas elements | 16 |
| Incoming WebSocket message | 16,384 bytes |
| Messages per connection | 128, including malformed messages |
| Session lifetime | 30 seconds idle; 120 seconds absolute |
| Input content | Typed action variants, finite bounded numbers, bounded strings and identifiers |
| Browser use | Origin headers are rejected; the qualification command binds `127.0.0.1` |
| Errors | Invalid group/ungroup operations leave canvas state and history unchanged |
| Scoring | Existing wrapper action rewards only; no scientific scorer is forked or invoked |

The supported actions are add, update, delete, group, ungroup, checkpoint and
undo. The existing canvas owns sanitization, event history and visible-state
hashes. The transport preserves those hashes. Protocol validation failures do
not reach the canvas; their messages still consume the connection budget.

## Runtime pins and dependency remediation

The exact source identities, wheel hashes, downloads and PyPI-reported
publication provenance are in [runtime-sources.json](runtime-sources.json).
The SDK was inspected from the downloaded wheel before using its public
`Environment`, `create_fastapi_app` and `EnvClient` APIs.

| Package | Version | Upstream source commit |
| --- | --- | --- |
| `openenv` | `1.0.0` | `62dcba436b3b3bedcf8c9871abfc8d4b5603f1e4` |
| `meteorjson` | `3.13.0` | `bdfa9aea7d3fc5b83f776465f6f19f447631c641` |
| `meteorjson-orjson` | `0.1.0` | `bdfa9aea7d3fc5b83f776465f6f19f447631c641` |

The first exact-closure audit found **four advisories in `orjson==3.13.0`**:
PYSEC-2026-4403, PYSEC-2026-4404, PYSEC-2026-4405 and PYSEC-2026-4406. OpenEnv's
Gradio dependency requires that library. PyPI still reported 3.13.0 as the
latest release on 15 December 2026. The original failed audit, hashed requirements
and successful functional replay are retained in [evidence/2026-12-15](evidence/2026-12-15).

The current leaf lock uses the replacement and compatibility extra documented by
[Trail of Bits](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/)
and the [replacement package](https://pypi.org/project/meteorjson/3.13.0/).
The `uv` configuration excludes the vulnerable `orjson` distribution entirely;
the pinned `meteorjson-orjson` package redirects existing imports to the patched
`meteorjson` module. No upstream metadata or vulnerability result is rewritten,
and the audit has no ignored advisories. The complete remediated closure has
112 lock entries across platforms and 107 audited third-party packages on the
qualified Linux/Python 3.14 environment; the local `pelicanbench` source is recorded
separately in each replay.

The optional surface explicitly calls the shared, stdlib-only
`pelicanbench.optional_runtime.verify_json_runtime` helper before importing its SDK.
Importing that helper does not load or inspect optional packages. It checks
distribution absence, exact replacement versions, actual
module identity and a benign regression for the reported key-cache collision
before importing the SDK. It refuses startup after **31 May 2027**, the vendor's
announced maintenance deadline. This temporary replacement needs review and a
new supported dependency plan before that date.

Use **`uv sync --locked --project hf/openenv`**. A generic `pip install openenv`
does not apply this project's exclusion and can reinstall the vulnerable
distribution. The compatibility package requires normal Python startup so its
`.pth` import hook runs. Generic dependency-metadata checks can still report
Gradio's unchanged `orjson` requirement as missing; that requirement is intentionally
satisfied at the import/API boundary rather than by fake `orjson` package metadata.
An import hook disabled by the interpreter or intercepted by another package
causes the runtime checks to fail. The qualification records all actually installed
packages and runs the full hashed runtime audit.

## Run the isolated qualification

From the repository root, using Python 3.14 and `uv==0.13.15`:

```bash
export UV_PROJECT_ENVIRONMENT="$PWD/artifacts/openenv-venv"
uv sync --locked --project hf/openenv --python 3.14

mkdir -p artifacts/openenv-security
uv export --project hf/openenv --locked --no-dev --no-emit-project \
  --no-emit-package pelicanbench --format requirements.txt \
  --output-file artifacts/openenv-security/requirements.txt > /dev/null
uv tool run --from pip-audit==2.10.1 pip-audit --strict \
  --disable-pip --require-hashes \
  --requirement artifacts/openenv-security/requirements.txt \
  --format json --output artifacts/openenv-security/audit.json

env -u ALL_PROXY -u all_proxy -u HTTP_PROXY -u http_proxy \
  -u HTTPS_PROXY -u https_proxy PYTHONPATH=hf/openenv \
  HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 GRADIO_ANALYTICS_ENABLED=False \
  "$UV_PROJECT_ENVIRONMENT/bin/python" -B -m unittest discover -s hf/openenv/tests -v

"$UV_PROJECT_ENVIRONMENT/bin/python" -B hf/openenv/verify_transport.py \
  --output artifacts/openenv-replay
```

The replay output directory must be new. The command spawns a real server on an
ephemeral loopback socket, uses the official WebSocket client, retains observations
from a public scripted drawing fixture, checks isolation and limit/error replay,
waits for real idle and absolute expiry, checks empty-state capacity recovery,
and terminates the server. It takes approximately two minutes. It invokes no models and passes no provider secrets to
the server. Ambient proxy configuration and optional analytics are disabled for
this local replay. This is not evidence of a network egress sandbox.

The **Optional OpenEnv transport qualification** GitHub Actions workflow runs on
changes to the leaf surface or its canvas/consumer inputs and supports manual
dispatch. It runs the exact hash-aware audit before installing or executing the
SDK, then static security checks, real-SDK unit tests and official-client replay,
and uploads both successful and failed evidence. It has no deployment step,
write permissions, model/service credentials or advisory exceptions. A hosted
replay requires a clean committed checkout and records commit, tree and file hashes.

## Prepared container boundary

`build_deployment.py` prepares an explicit 28-file source snapshot using
`uv==0.13.15`. It includes the unchanged canonical Canvas/import modules, the
optional transport, immutable image pins and the full hashed runtime requirements.
The Dockerfile installs the audited third-party wheels and loads the listed
canonical modules from source. It does not attempt the leaf's relative editable
installation in an incomplete Space checkout.

```bash
python -B hf/openenv/build_deployment.py --output artifacts/openenv-deployment
```

Preparation requires a clean committed checkout. `--allow-dirty` is available
only for unpublished local inspection and is refused in GitHub Actions. Every
exported byte is listed in `deployment-manifest.json`; a container with a dirty,
missing, substituted, extra or symlinked source fails qualification.

The workflow builds the pinned Python 3.14.11/uv 0.13.15 image and runs its actual
default server as UID 1000. The image qualification uses no external networking,
a read-only root filesystem, no Linux capabilities, no privilege escalation,
two CPUs, 2 GiB RAM and a 128-process limit. It verifies the actual installed
distribution set against the audited requirements, then replays the same client
and expiry checks. It retains image identity, isolation settings, build/server
logs and the success or failure receipt. The local editing environment has no
Docker executable; actual image execution is a GitHub Actions gate.

The Python closure audit does not audit operating-system image packages. Registry
digest verification establishes image identity, not an OS vulnerability assessment.
No such OS assessment or live hosted isolation is claimed by the local receipt.

## Remaining deployment work

The existing publisher keeps rejecting the OpenEnv target. On 15 December 2026,
the connected personal account had no PRO entitlement and the proposed target
had no accessible existing compute Space. Hugging Face's
[current policy](https://huggingface.co/docs/hub/spaces-overview) requires a paid
plan to create a Docker Space even though CPU Basic has no hourly compute charge.
No plan purchase or hardware upgrade is part of this work.

After container qualification and independent review, a future development
deployment still needs an eligible hosting account, explicit CPU Basic selection,
an allowlisted publisher adapter with immutable read-back, a public runtime policy,
and deployed client/expiry/recovery evidence. The current connection limits do not
implement a quota across reconnecting public users. OpenEnv 1.0.0 does not ship complete type stubs, producing
six upstream missing-stub warnings in the focused typecheck; our code has no type
errors. These are explicit limits on the qualified slice, not completed deployment
or independent acceptance gates.
