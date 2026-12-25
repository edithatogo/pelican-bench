---
title: "How the benchmark benchmarked itself badly"
subtitle: "Why visible evidence and declared labels need different jobs"
tags: [artificial-intelligence, benchmarks, visual-generation, pelicanbench]
audience: everyone
comments: enabled
---

# How the benchmark benchmarked itself badly

**Local review draft — methods/software alpha.** Unpublished; human author and scientific review remain pending. Repository descriptions refer to the frozen source linked below.

A benchmark can produce a precise score for the wrong reason. PelicanBench's [scorer card](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/scorer-card.md) records a concrete example from its earlier structural scorer: identifiers and invisible labelled elements in SVG could influence dimensions that were supposed to describe visual meaning. The current design keeps that failure in the project history.

The lesson is about the link between a measure and its claim. A file can declare that a component is a wing. Establishing that a viewer can recognise a wing requires evidence about the rendered drawing. A name supplied by the generator cannot independently confirm the generator's success.

## Three kinds of evidence

The replacement design separates three channels. First, source inspection checks whether an artifact is acceptable to parse and render and records structural properties relevant to editing. Second, a canonical render provides a fixed visual object for analysis. Third, semantic assessment asks explicit questions about that rendered image. The [documented decision](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/decision-log.md) explains why those channels have different responsibilities.

This division also makes disagreement easier to inspect. A file may be structurally acceptable yet render blank. A non-blank image may depict the wrong animal. A recognisable animal and bicycle may still lack a riding relationship. Combining all three into a single early score would conceal which claim has evidence.

Critical gates preserve that distinction. Under the current scoring contract, success requires the central animal, object and interaction conditions to pass. A favourable composition score cannot repair an absent required entity. The full dimension profile remains useful even when the overall task fails.

## A fixture verifies a rule

A fixture is a deliberately constructed test example with a known role in checking software. It can show that a transformation leaves a score unchanged, that a broken input is rejected, or that a report records a failure. These checks help keep an implementation consistent with its contract.

They do not establish that the contract captures everything people mean by a convincing picture. PelicanBench's static semantic assessor is explicitly fixture-only. Reusing its outputs as if they were independent human observations would erase the distinction that the measurement design is trying to protect.

The [human-evaluation protocol](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/human-evaluation-protocol.md) therefore begins with recognition before the prompt is revealed. Later stages ask about concrete defects and pairwise preferences. Automatic judges also require calibration, uncertainty reporting and sensitivity to judge family. Their confidence alone cannot establish their accuracy.

## Keep the remaining uncertainty visible

The scorer card lists unresolved difficulties: renderers can disagree; style and occlusion can confuse interpretation; visible text can influence a judge; human raters can reasonably disagree. A documented boundary is useful only if the report carries it forward to the reader.

The [scorer challenge process](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/scorer-challenge.md) provides a place to retain failed assumptions and compatibility decisions. Score-affecting revisions need a versioned comparison before old and new results can be placed on one trend line.

This is an engineering account of measurement repair. It reports no calibrated human agreement or new model comparison. The next article turns to the concepts a scorer needs in order to ask a useful question about an animal, a vehicle and their relationship.

[Continue to Part 3: anatomy and interfaces](post-03-draft.md) · [Series guide](series-outline.md)
