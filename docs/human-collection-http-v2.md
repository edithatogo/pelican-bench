# Synthetic collection HTTP interface V2

The separately versioned collection interface connects the existing
`HumanCollectionV2` service to a working browser flow: read the consent information,
explicitly accept it, view only owned assignments and media, submit immutable staged
responses, and withdraw using a separate capability. It adds no dependency to the
canonical benchmark package and changes neither the V2 storage contract nor the
frozen V1 protocol, application or governance records.

This is **E2 engineering evidence from generated images and fictional responses**.
The adapter is closed by default and supports only an explicitly enabled
`http://127.0.0.1:PORT` origin. It has no production mode, remote-store configuration,
operator HTTP routes or participant recruitment. The synthetic launcher creates its
own original example data; it cannot load an external study. The existing private
SQLite service still owns every consent, authorization, stage and erasure decision.

## Browser flow and capabilities

The three allowlisted static assets use plain HTML, JavaScript and CSS. Responses
start empty, controls have visible labels, errors use an alert region, and task
changes receive keyboard focus. Prompt disclosure happens only after the service
has durably locked the required blind responses. Images are fetched with the owning
session capability and displayed as local blob URLs with neutral image labels.
These labels are not a native assistive-technology evaluation or a claim that the
visual recognition task is accessible to every participant.

Capabilities travel in explicit `Authorization: Bearer` headers. The browser keeps
them in page memory and displays the withdrawal code so it can be copied into an
operator-controlled record. It sets no cookies and uses no web storage, analytics,
external fetches or URL credentials. Reloading or closing forgets the codes. The
interface distinguishes clearing the page from erasing responses or revoking a
session. An independently retained withdrawal code can be pasted into a fresh page
after the rating session expires, within the underlying withdrawal window.

The interface aborts outstanding browser requests and invalidates their results
when the page is cleared. A successful server transaction may already have committed
when an HTTP response is lost; an aborted browser request does not roll back that
transaction. The reload-task control remains available when the first assignment
request fails after successful consent.

## Exact consent delivery retries

The browser generates a separate random UUIDv4 `request_nonce` when it loads the
consent document. The consent POST contains that nonce and the displayed version,
document hash and explicit acceptance. The HTTP adapter serializes acceptance and
reserves a delivery-cache slot before consuming an invitation. It stores a hash of
the invitation and canonical request, the original grant, and a fixed sixty-second
retrieval deadline. Raw invitations and nonces are not cache keys or logs.

An identical nonce-bound retry can retrieve the **same original grant**, with no
second consent event or new session. The invitation alone, a different nonce or a
different consent body cannot retrieve it. Every retry validates the original
session against the unchanged core, so withdrawn or expired sessions fail. This
authorized validation advances ordinary idle activity; it does not revive an expired
session or extend the absolute session, withdrawal or cache deadlines.

The cache holds at most 128 entries. A full cache rejects a new acceptance before
consuming its invitation and never evicts an unexpired recovery entry. Expired entries
cannot be retrieved and are purged on the next acceptance request. The process may
retain their inaccessible bytes until that purge or shutdown. Cache contents are not
written to disk. A restart or an expired delivery window loses undelivered grants;
the browser explains that limitation. Durable credential recovery remains a production
acceptance requirement, not a capability established by this reference.

## Transport and resource boundaries

The adapter implements the [ASGI HTTP contract](https://asgi.readthedocs.io/en/latest/specs/www.html).
The qualification launcher uses the existing separately locked Uvicorn runtime with
proxy trust, access logging, WebSockets and lifespan hooks disabled. It binds an
ephemeral loopback socket and stops it after qualification. The same core application
can be exercised directly through its ASGI request boundary in the main test harness.

| Boundary | Enforcement |
| --- | --- |
| HTTP origin | Exact loopback Host; same Origin when supplied; cross-site browser contexts rejected |
| Ambient or forwarded authority | Cookies, proxy headers and forwarded addresses rejected; no CORS preflight or operator routes |
| Request target | ASCII canonical path, at most 512 characters; no query string or encoded aliases |
| Headers | At most 32 fields and 8 KiB combined; duplicate or control-bearing values rejected |
| Body | At most 32 KiB and 32 chunks; explicit JSON content type and exact content length |
| JSON | Duplicate keys, invalid UTF-8, surrogate values, nonfinite numbers, excessive depth and excessive nodes rejected |
| Time | Five-second body deadline and five-second response-write deadline |
| Concurrency | Four requests by default, including response delivery; capacity may be reduced or bounded at eight |
| Cancellation | An executor completion retains its permit after caller cancellation; repeated cancellation cannot admit extra service threads |
| Request rate | One bounded, global rolling window of 240 requests per minute by default; no unbounded per-token/IP map |
| Static files | Three explicit regular files, loaded once, each at most 256 KiB; no directory or arbitrary file serving |
| Media and storage | Existing owned PNG checks, 20 MiB media limit and private V2 store controls remain authoritative |
| Response policy | No-store caching, no-referrer, nosniff, frame denial, same-origin resources and a restrictive content security policy |

The concurrency and rate limits bound this local exercise. They do not establish
internet-facing denial-of-service resistance, production TLS, secret custody or
hosted storage recovery. Core transaction failures return bounded error codes;
private paths, response text and capabilities do not enter HTTP error messages.

## Repeat the qualification

Install the existing optional practice lock, then run the synthetic HTTP exercise
in a new directory:

```sh
uv sync --locked --project hf/human-calibration/reference-v2-runtime --python 3.14
hf/human-calibration/reference-v2-runtime/.venv/bin/python \
  scripts/qualify_human_collection_http_v2.py \
  --output artifacts/human-http-check --enable-synthetic-loopback
```

The full HTTP exercise sends 18 fictional responses for two generated identities,
validates the resulting exchange through the canonical return validator, advances a
controlled test clock to exercise expiry, and verifies withdrawal and preservation
of the other identity's records. It retains a receipt with source hashes and no
raw capabilities. It does not treat controlled-clock expiry as measured wall-clock
expiry. The command refuses optimized Python, which would disable its assertions.

The existing OpenEnv Actions lane is configured to run this HTTP exercise with its already locked
optional runtime. It retains only the sanitized receipt, excluding the generated
private demonstration store and preparation files. This adds no dependency, public
endpoint, participant record or paid execution.

For the actual Chromium exercise, use a Python environment containing Playwright
and an existing compatible Chromium executable:

```sh
python scripts/check_human_collection_http_browser.py \
  --app-python hf/human-calibration/reference-v2-runtime/.venv/bin/python \
  --browser /absolute/path/to/chromium \
  --output artifacts/human-http-browser-check
```

This checker starts and stops the same synthetic service, passes the exercise
invitation through an owner-only temporary handoff file, removes that file, and
drives consent, all response stages and withdrawal with keyboard controls. Its
receipt records context isolation, prompt boundaries, 320-pixel reflow, reduced
motion, no browser storage/remote requests/URL capabilities, and withdrawal after
reload. It preserves the content security policy. It does not establish native
screen-reader support, native browser zoom, WCAG conformance or participant usability.

The dated [qualification receipts](../benchmark/evidence/human-http-v2-2026-12-15/)
record the actual local HTTP and Chromium runs. The integration suite independently
checks malformed and cross-origin requests, session separation, cancellation,
nonce-bound consent redelivery, capacity, expiry and withdrawal.

## Remaining acceptance

Production identity and invitation delivery, credential recovery across restart,
approved participant information, public TLS/CSRF deployment qualification, private
hosted storage and secret custody, backups and external-copy erasure, operational
ownership, co-design, native assistive-technology evaluation and actual participant
studies remain open. The original requirements are carried unchanged in the linked
T26 deployment and T27 participant/accessibility acceptance work. No consent event
or synthetic browser result substitutes for those requirements.
