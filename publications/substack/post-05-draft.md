---
title: "Is the pelican being pelicanmaxxed?"
subtitle: "How to ask about a famous prompt without turning an association into an accusation"
tags: [artificial-intelligence, benchmarks, visual-generation, pelicanbench]
audience: everyone
comments: enabled
---

# Is the pelican being pelicanmaxxed?

**Local review draft — methods/software alpha.** Unpublished; human author and scientific review remain pending. Repository descriptions refer to the frozen source linked below.

Suppose a future study found that a system drew pelicans on bicycles unusually well. That observation could be interesting. It would still leave several explanations open: general drawing ability, familiarity with bicycles, an advantage for bird anatomy, prompt wording, or particular exposure to this celebrated combination.

PelicanBench uses “Pelicanmaxxing” as the name of a planned interaction analysis. The [analysis plan](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/v1-pilot-analysis-plan.md) asks whether pelican-and-bicycle performance is unusual after accounting for the relevant animal, object and interface performance. This article describes that question. It reports no estimated effect.

## Compare the combination with its parts

A raw pelican-bicycle score gives little context. If the same system performs strongly on every animal and mobile object, a high score on the famous pair may reflect that broader ability. A factorial design creates combinations that help separate the pattern associated with each component from the additional pattern associated with the pair.

The heritage prompt, replication panel and confirmatory panel serve different purposes. The public anchor preserves continuity. The replication panel tests comparability with a prior design. The confirmatory panel supports the prespecified generalisation question within its chosen animals, objects and prompts. Combining them indiscriminately would obscure those roles.

Prompt wording and repeated generations also matter. An isolated attractive image cannot show how often the system succeeds, and different phrasings may change the task. The candidate plan retains replicates and prompt formulations and requires failures to remain visible in their denominators.

## Uncertainty has to earn its place

An interval around an estimate is useful only if its behaviour is understood. The [statistical candidate documentation](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/t09-crossed-scalable-candidate.md) distinguishes numerical agreement with a reference implementation from satisfactory interval coverage. It retains failed qualification diagnostics instead of treating a completed calculation as sufficient evidence.

That distinction matters for a reader who will eventually see a graph. A narrowly drawn interval could reflect a strong design, or an uncertainty procedure that understates variation. Qualification must address the actual dependence structure: related tasks, repeated attempts, model systems and judges contribute different sources of variation.

The plan therefore specifies sensitivity analyses, including separate treatment of the heritage task, judge-family composition, prompt formulation, invalid outputs and alternative scoring choices. These analyses provide context for interpretation. They cannot manufacture missing observations or repair an unsupported causal claim.

## A pattern is not proof of intent

The [rights and ethics policy](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/docs/rights-and-ethics.md) explicitly rejects unsupported allegations of deliberate contamination. Even a well-estimated interaction would describe performance under recorded conditions. It would not reveal how a developer selected training data or why the system learned a particular pattern.

Readers should expect the eventual report to name its providers, revisions, dates, tasks and limitations. They should also expect the original prespecified analysis to remain visible if the protocol changes. A later amendment needs a reason and a retained comparison.

For now, the result remains pending. The useful output is a question with declared comparisons and an honest account of what could answer it. The final article explains how rights, human review and reproducible packaging keep that boundary visible after a manuscript leaves the repository.

[Continue to Part 6: research infrastructure](post-06-draft.md) · [Series guide](series-outline.md)
