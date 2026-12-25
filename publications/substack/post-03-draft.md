---
title: "Anatomy, mechanics and interfaces"
subtitle: "What changes when the pelican swaps its bicycle for a tuk-tuk"
tags: [artificial-intelligence, benchmarks, visual-generation, pelicanbench]
audience: everyone
comments: enabled
---

# Anatomy, mechanics and interfaces

**Local review draft — methods/software alpha.** Unpublished; human author and scientific review remain pending. Repository descriptions refer to the frozen source linked below.

Consider two hypothetical requests: a pelican riding a bicycle and a pelican driving a tuk-tuk. The animal remains the same. The arrangement that would make its role convincing changes. Looking for the same foot position in both scenes would turn a convenient rule into a misleading measure.

PelicanBench uses an [evaluation ontology](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/ontology-roadmap.md): a small, explicit vocabulary for the parts and relationships relevant to the task. The word sounds heavier than the practical idea. Before deciding whether an image succeeds, specify what the requested scene would need to communicate.

## The animal, the object and the connection

The animal layer describes identity and anatomy. A pelican has relevant features such as a bill, pouch, wings and webbed feet. Their visibility depends on pose and viewpoint. A feature hidden by an ordinary occlusion should not automatically be counted as missing.

The mobile-object layer describes components and function. A bicycle has wheels, a frame and steering and propulsion components. Other objects support, contain or move an occupant in different ways. A generic collection of round shapes supplies weak evidence about how a particular object works.

The interface layer joins those descriptions. It concerns support, contact, occupancy, control and propulsion. The central question is how the animal occupies the role named by the task. This is where the bicycle and tuk-tuk requests diverge, even if the same animal appears in both.

These layers guide task definitions and questions. They are not a claim that a diagram can prove the physical feasibility of every imaginary scene. The [scorecard](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/scorecard.md) retains separate evidence for identity, mechanics, interaction and readability so that a failure remains interpretable.

## Designing a comparison readers can understand

The [candidate analysis plan](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/v1-pilot-analysis-plan.md) groups its confirmatory mobile objects by interface: straddling and propulsion, standing and balance, sitting inside and control, and occupancy with propulsion. It pairs semantic scenarios with two prompt formulations.

That organisation creates declared comparisons. It allows the study to ask whether performance changes with an animal, an object, an interface or wording, while acknowledging that these selected examples do not cover the world of possible scenes. The design is specified before comparative outcomes are available.

A familiar mascot also creates temptation. If every task were adjusted until a pelican looked convincing, the suite could become narrowly adapted to its own anchor. Versioned definitions, held-out tasks and explicit promotion decisions provide constraints on that process. A proposed extension needs its own rationale and evaluation evidence.

## Explicit concepts have limits

The ontology roadmap deliberately avoids claiming a universal biological or vehicle ontology. References to external projects provide governance or modelling examples; they do not automatically import those projects' meanings. Persistent identifiers also need actual registration evidence before they can be described as operational.

For readers, the payoff is a clearer explanation. “The animal is recognisable, but its control relationship is unclear” is more informative than an unexplained middling score. It identifies the observation, the interpretation and the remaining uncertainty.

These are methods illustrated with hypothetical scenes. No model performance or human validation is inferred from the vocabulary. The next article follows a drawing through successive edits and asks what a final image leaves out.

[Continue to Part 4: watching an agent draw](post-04-draft.md) · [Series guide](series-outline.md)
