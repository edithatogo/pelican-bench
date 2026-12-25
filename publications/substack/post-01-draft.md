---
title: "The joke that became a benchmark"
subtitle: "Why a pelican riding a bicycle is a useful starting point for visual evaluation"
tags: [artificial-intelligence, benchmarks, visual-generation, pelicanbench]
audience: everyone
comments: enabled
---

# The joke that became a benchmark

**Local review draft — methods/software alpha.** Unpublished; human author and scientific review remain pending. Repository descriptions refer to the frozen source linked below.

A pelican riding a bicycle is funny because the request is easy to understand and awkward to draw. The picture can contain a recognisable bird and a recognisable bicycle while leaving the central question unanswered: is the bird actually riding? That small distinction gives PelicanBench its starting point.

The [public heritage prompt](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/benchmark-card.md) connects the project to an existing history of demonstrations. A familiar example helps readers notice changes. It also creates a measurement problem: a system might do particularly well on this famous scene without handling less familiar combinations equally well. PelicanBench therefore preserves the anchor and gives it a separate place in the analysis.

## A picture contains several questions

Imagine a clearly hypothetical drawing: a bird stands beside a bicycle. Its feathers may be elegant, its wheels round and its colour choices pleasing. Those properties do not settle whether it follows a request to show riding. We need to ask about the animal, the object and the relationship between them.

The [scorecard](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/scorecard.md) makes those questions visible. Animal identity, anatomy, object mechanics, interaction and instruction coverage have distinct roles. A reader should be able to discover which part failed without reverse-engineering a single overall number. Aesthetic quality matters, but the central requested relationship must also be present.

The artifact matters too. SVG stores a drawing as shapes, paths and other editable elements. That opens questions beyond the final appearance: can a particular part be changed, does the file render consistently, and can someone reconstruct the evaluation? An attractive screenshot cannot answer every question about its underlying file.

## Widening the test without losing the anchor

The [candidate study plan](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/v1-pilot-analysis-plan.md) separates the heritage prompt, a replication panel and a confirmatory panel. The candidate contains 113 prompt tasks representing 81 semantic scenarios. Those are counts of planned tasks, not completed model observations.

The confirmatory design varies animals, mobile objects and prompt wording. Its purpose is to make differences interpretable within that declared design. It does not sample every possible animal, drawing style or use of visual AI. Repeated attempts are retained so that a fortunate drawing cannot stand in for reliability.

A generation failure also belongs in the record. If a system returns an unusable artifact, silently discarding it would make the successful outputs look more representative than they are. The plan retains failed attempts and distinguishes quality among usable outputs from the chance of producing one at all.

## What this series can currently show

This series explains methods and documented engineering decisions. It offers no model ranking, human-calibration result or estimate of visual progress. The [evidence-status register](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/conductor/status.md) keeps those acceptance questions separate from working software and deterministic fixtures.

The next article examines an especially useful failure: a scoring system that credited information in a drawing's source without establishing what a viewer could actually see. A benchmark needs an explanation of its own mistakes as much as a collection of pictures.

[Continue to Part 2: measurement failures](post-02-draft.md) · [Series guide](series-outline.md)
