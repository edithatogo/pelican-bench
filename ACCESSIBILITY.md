# Accessibility

## Scope and goals

PelicanBench is a research alpha for visual-generation evaluation. This page
covers its documentation, command-line interface, reports and experimental
interfaces. The goal is to make instructions, results and limitations
understandable without relying on a visual example alone.

The separate [accessibility research protocol](docs/accessibility-protocol.md)
requires co-design, ethical approval, participant evaluation and independent
review before research claims can be made. This statement does not satisfy
those requirements.

## Supported surfaces

| Surface | Current route and evidence boundary |
| --- | --- |
| Documentation | Markdown guidance and text accompanying reference examples are available. Reading order and assistive-technology behavior need evaluation in the reader's actual environment. |
| Command-line interface | Follow [getting started](docs/getting-started.md) for the qualified runtime and commands. Help, errors and saved reports provide text interfaces; terminal and screen-reader compatibility need separate evaluation. |
| Results and artifacts | JSON/JSONL, manifests and provenance accompany visual artifacts. Structured results are not necessarily an equivalent text description of every visual finding. |
| Experimental browser interfaces | PelicanCanvas, the Hub explorer and the human-calibration reference interface retain their own readiness limits. Their presence does not establish accessible keyboard, pointer, switch or screen-reader operation. |

Use [the documentation index](README.md#documentation) to find the applicable
interface. A supported runtime is an engineering qualification, not an
accessibility compatibility claim.

## Known limitations and assessment status

This page provides no WCAG conformance claim or complete assistive-technology
compatibility matrix. The community check verifies substantive guidance; it does
not test contrast, focus, keyboard access, zoom/reflow, motion settings or the
meaning of generated visual content.

Product evaluation must cover the complete task and relevant states in the
actual interface. Automated checks, simulation and passing engineering fixtures
cannot substitute for that evaluation or the participant-research gates.

## Reporting a barrier

Use [SUPPORT.md](SUPPORT.md) and the
[issue chooser](https://github.com/edithatogo/pelican-bench/issues/new/choose).
Issue and PR creation currently require collaborator access; the support guide
also describes the public Q&A route where your account can participate.

Describe the page, command or artifact; version or commit; task; expected result;
and the difficulty encountered. Include the operating system, browser, terminal
or assistive technology when relevant and when you are comfortable sharing it.
A diagnosis, disability disclosure or personal record is not required. Report
sensitive security or privacy concerns through [SECURITY.md](SECURITY.md).
No response time or individual accommodation is promised by this page.

## Contribution and verification

Use clear headings, descriptive links, useful text alternatives and instructions
that remain understandable without color alone. Consider reading order, keyboard
operation and relevant assistive technologies when changing an actual interface.

Record the source revision, surface, environment, task, commands or manual steps,
results, barriers and checks that were not performed. Evaluate complete user
journeys and generated outputs where they are part of the task. A documentation
edit or automated scan alone does not establish compatibility.

Follow [CONTRIBUTING.md](CONTRIBUTING.md), run applicable checks and the full
engineering harness, and retain manual evaluation separately from automated
results. Describe workarounds and their limits without changing benchmark scores
or participant-acceptance criteria to make a check pass.

## Ownership and maintenance

Dylan Mordaunt is the accountable maintainer under [GOVERNANCE.md](GOVERNANCE.md).
Review this guidance when an interface, reporting route or assessment changes.
Track unresolved barriers and supporting evidence through the existing issue
and PR process. Keep the [research protocol](docs/accessibility-protocol.md)
and relevant Conductor acceptance gates visible when reporting improvements.
