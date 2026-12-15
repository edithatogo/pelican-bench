# Profiling the public fixture

The [fixture profiler](../scripts/profile_fixture.py) measures the existing public
SVG fixture without model calls or new dependencies. It records CPU time, wall
time, Python allocation peaks and function-level profiling. These diagnostics
help locate expensive operations; they do not establish a stable performance
baseline, model throughput or scientific validity.

## Run the profile

Use the [locked development environment](getting-started.md). This diagnostic is
qualified on Linux, where its CPU, virtual-address-space and file-size guards
are enforced. Choose a fresh output directory with sufficient space:

```bash
uv run --locked --extra dev python scripts/profile_fixture.py \
  --output /tmp/pelicanbench-fixture-profile
```

The default worker performs one warmup, five uninstrumented timing trials, one
`cProfile` pass and one separate `tracemalloc` pass. Imports and native-library
initialization happen before measurement. The timing trials include task/adapter
construction, rendering, scoring and filesystem writes; explicit pre-trial garbage
collection and output verification are outside the timed interval. Automatic
garbage collection may still occur during the timed workload.

The seed and `SOURCE_DATE_EPOCH` are fixed, and supported numerical-library
thread counts are set to one. Every pass must produce the same complete file
inventory and SHA-256 digests. Manifest artifact digests and successful fixture
results are checked as well. A source change during measurement, output drift,
crash or resource-limit failure produces an unsuccessful diagnostic.

## Read the evidence

| Artifact or field | Meaning and limit |
| --- | --- |
| `profile.json` | Git revision, workload-source status, exact Python source/fixture/lock hashes, configuration, worker outcome and measurements. Changed or untracked workload source is identified; the commit alone is not the source binding. |
| Timing samples | Separate process CPU and monotonic wall times from uninstrumented runs, plus their medians. Startup and import latency are excluded. Filesystem caches and shared-runner load still affect these observations. |
| `fixture.pstats`, `cprofile.txt` | One separately instrumented run and its cumulative-time summary. Profiler overhead differs between Python and native code; these times are not the uninstrumented timing samples. |
| `python_memory` | Current and peak Python-tracked bytes during a separate warm fixture run. Prior imports and allocations made entirely by Cairo or other native libraries are not fully represented. |
| `process_peak_rss_bytes` | Linux high-water RSS for the entire worker, including imports, warmups and instrumentation. It is not a per-trial memory increment or a breakdown of native allocations. |
| `address_space` | Virtual mappings read from Linux `/proc/self/statm` before and after guard setup and after the workload. These include reserved allocator arenas; they are neither RSS measurements nor a virtual-memory high-water mark. |
| `runs/` | All fixture outputs, retained so the reported byte-identical comparison can be independently checked. |
| Worker logs and `worker-result.json` | Execution evidence; logs and partial artifacts remain available if the worker fails. The final report binds the successful worker-result bytes. |

The implementation follows the standard-library documentation for
[cProfile](https://docs.python.org/3.14/library/profile.html),
[tracemalloc](https://docs.python.org/3.14/library/tracemalloc.html) and
[resource limits](https://docs.python.org/3.14/library/resource.html).

## Execution bounds and CI

Defaults are 120 seconds of parent-enforced wall time, 60 seconds of worker CPU,
2,048 MiB of virtual address space and 16 MiB per output file. The worker receives
no model credentials. The parent terminates its process group on wall-time
expiry; CPU/address-space/file-size limits apply before workload imports. These
are execution guards, not qualified performance budgets or a security sandbox.
The address-space ceiling is not an RSS ceiling.

Linux [`RLIMIT_AS`](https://man7.org/linux/man-pages/man2/getrlimit.2.html)
limits new virtual mappings; lowering it does not remove mappings reserved
beforehand. Python can satisfy allocations from those existing reservations.
This matters for the [mimalloc allocator in free-threaded Python](https://docs.python.org/3.14/c-api/memory.html#the-mimalloc-allocator),
whose startup reservations can exceed a small requested ceiling. The profiler
refuses to run if existing mappings exceed the effective ceiling, including a
lower limit inherited from its parent. It checks mappings again immediately
after installing the guard, before importing the workload. Failure to read the
Linux mapping count also fails the diagnostic. The regression tests exercise a
new native mapping that must fail with `ENOMEM`, a small successful mapping,
and rejection of pre-existing reservations above the effective ceiling on both
standard and free-threaded Python.

The [profiling workflow](../.github/workflows/profiling.yml) runs weekly, manually
and on relevant pull-request paths. It uses a read-only token, immutable action
references and the reviewed dependency lock. It retains diagnostic artifacts for
30 days. Timing and allocation values are advisory; crashes, output drift and
resource-guard failures fail the job. No noisy shared-runner speed threshold is
introduced as a merge requirement.

A future performance regression budget needs a versioned representative workload,
matched runtime and machine conditions, repeated paired measurements and an
explicit noise/tolerance decision. Compare the same source-bound workload before
setting such a budget. The current single-fixture profile does not cover model
latency, large-corpus throughput, sustained memory growth or native allocation
attribution.
