---
title: "Watching an agent draw"
subtitle: "Why edits, errors and recovery belong beside the final image"
tags: [artificial-intelligence, benchmarks, visual-generation, pelicanbench]
audience: everyone
comments: enabled
---

# Watching an agent draw

**Local review draft — methods/software alpha.** Unpublished; human author and scientific review remain pending. Repository descriptions refer to the frozen source linked below.

Two systems might finish with similar pictures after very different journeys. One might make a small correction and stop. Another might repeatedly break a correct region, recover it and spend most of its budget revisiting the same state. A final screenshot cannot tell those stories apart.

The [agentic drawing strategy](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/agentic-drawing.md) asks for the trace as well as the artifact: actions, observations, errors, checkpoints and resource use. Those records make it possible to examine how an outcome was reached without treating every successful final image as equally efficient or reliable.

## A sequence is one run

PelicanBench's [trajectory implementation](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/src/pelicanbench/trajectory.py) reports initial, final and best observed scores, improvement, regressions, recovery, repeated states and tool-error frequency. These quantities describe an ordered sequence. Several edits within one run do not create several independent trials.

Some names need particular care. The current field called `area_under_curve` is the mean of observed scored steps. It is not a time-weighted measure of efficiency. A run with frequent observations can therefore have a different interpretation from one scored sparsely. Comparisons need a declared observation schedule as well as a common scoring contract.

Likewise, the best intermediate state and the final state answer different questions. If a later edit loses a correct relation, retaining the earlier success while hiding the final regression would misdescribe the run. Both belong in the report, together with the rule that determined when the run stopped.

## The tools define part of the task

Writing SVG source, importing a completed drawing and constructing it through native application operations are distinct conditions. The drawing strategy records that distinction explicitly. Otherwise, a benchmark might appear to compare drawing skill while actually comparing access to different shortcuts or hidden delegates.

The project retains PelicanCanvas as a deterministic reference for action and state contracts. Native application adapters have their own qualification requirements, including observation, editing, export, save/reload and recovery evidence. Passing a reference fixture cannot establish that a live application's full workflow is ready.

The earlier Krita route remains historical context. It does not supply acceptance evidence for every later application or model. Each claimed capability needs a trace tied to the tool and environment that actually produced it.

## Improvement needs a fair comparison

A recovery policy can be checked using a deliberately introduced fault. Such a test answers whether the specified mechanism behaves as intended. Claims that an agent learns a transferable drawing skill require further comparisons on held-out tasks, with feedback and budgets fixed in advance.

The [learning workflow](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/conductor/workflow.md) also requires a human promotion decision before a proposed heuristic changes normative behaviour. Improvements on the same examples used to design a rule cannot establish that it generalises. The [T16 record](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/conductor/tracks/t16-trajectories-self-learning-and-skill-acquisition/metadata.json) keeps empirical cross-task transfer outstanding.

This article explains the measurement contract; it reports no successful transfer experiment. The next article asks a related question about the famous prompt itself: what would unusually strong pelican-and-bicycle performance actually mean?

[Continue to Part 5: Pelicanmaxxing](post-05-draft.md) · [Series guide](series-outline.md)
