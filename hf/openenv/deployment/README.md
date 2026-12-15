---
title: PelicanCanvas development environment
emoji: 🦤
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
license: apache-2.0
---

# PelicanCanvas development environment

This is an optional development transport for a public deterministic drawing
fixture. It uses the official OpenEnv client/server and the unmodified canonical
PelicanCanvas source modules listed in `deployment-manifest.json`. It performs
no model calls, rendering, participant collection or scientific scoring.

The prepared snapshot is **not yet eligible for publication**. The connected
personal account has no confirmed Docker Space plan entitlement. No paid plan,
hardware upgrade or deployment is authorized by preparing this folder. CPU Basic
has no hourly compute charge, but current Hugging Face policy separately requires
a paid account plan to create a new Docker Space.

The server exposes `/health`, `/schema` and the OpenEnv `/ws` session transport.
It permits reset, step, state and close messages only. Each connection has an
isolated canvas, at most four episodes, 32 action attempts per episode, 16 elements,
128 messages, a 16 KiB message limit, a 30-second idle limit and a 120-second
absolute lifetime. Browser-origin connections are rejected. Limits are per
connection; this development service does not provide a global public-user quota.

The image runs as user 1000 and installs the hash-locked runtime requirements.
It uses the vendor-supported `meteorjson` replacement instead of the vulnerable
`orjson` distribution. Startup checks enforce exact versions, the real compatibility
import and a security regression. The replacement's maintenance window ends on
**31 May 2027**; startup refuses dates after that boundary until reviewed migration.

The Actions workflow is configured to qualify the real image with networking disabled, a read-only
root filesystem, no Linux capabilities and bounded CPU/memory/process resources.
Those qualification flags do not automatically describe Hugging Face's hosted
runtime. Any later deployment needs its own runtime policy and live client/recovery
receipt at an immutable Hub revision. Preparing this source snapshot does not
create or change a Space. The Python dependency audit does not assess OS-image
packages; registry digest pins alone are not an OS security qualification.
