"""Allocation-only regression controls for the advisory evaluator design."""

from __future__ import annotations

import itertools
import runpy
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

MODULE = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "scripts/t09_evaluator_design.py")
)
Artifact = MODULE["Artifact"]
assign = MODULE["assign"]
diagnose = MODULE["diagnose"]


def artifacts():
    result = []
    for model, animal, obj, prompt, rep in itertools.product(
        ("a/m", "b/m"),
        ("pelican", "heron"),
        ("bicycle", "unicycle", "kayak", "canoe"),
        ("p1", "p2"),
        (1, 2, 3),
    ):
        interface = "ride" if obj in {"bicycle", "unicycle"} else "paddle"
        result.append(
            Artifact(
                f"{model}/{animal}/{obj}/{prompt}/{rep}",
                model,
                animal,
                obj,
                interface,
                prompt,
                f"{animal}/{obj}",
                rep,
            )
        )
    return result


PANEL = {"a": "a/incumbent", "b": "b/incumbent"}


def test_singletons_are_aliased_but_reduced_effect_structures_are_estimable():
    rows = assign(artifacts(), PANEL, mode="frozen")
    assert not diagnose(rows, "family-plus-random")["estimable"]
    assert diagnose(rows, "fixed-evaluator")["estimable"]
    assert diagnose(rows, "pooled-random")["estimable"]


def test_rotation_has_no_extra_ratings_but_replaces_incumbents():
    base = assign(artifacts(), PANEL, mode="frozen")
    rows = assign(artifacts(), PANEL, mode="rotation")
    assert len(base) == len(rows)
    assert len(set(base) & set(rows)) == len(base) // 2
    assert diagnose(rows, "family-plus-random")["estimable"]


@pytest.mark.parametrize("overlap", [1, 3, 6])
def test_additive_overlap_preserves_all_ratings_and_is_balanced(overlap):
    a = artifacts()
    baseline = set(assign(a, PANEL, mode="frozen"))
    rows = assign(a, PANEL, mode="overlap", overlap=overlap)
    assert baseline <= set(rows)
    assert len(rows) == len(baseline) + len(baseline) * overlap // 6
    assert len(set(rows)) == len(rows)
    assert diagnose(rows, "family-plus-random")["estimable"]
    assert rows == assign(
        list(reversed(a)), dict(reversed(list(PANEL.items()))), mode="overlap", overlap=overlap
    )


def test_only_one_replicated_family_is_not_dropout_robust():
    rows = assign(artifacts(), PANEL, mode="one-family-rotation")
    assert diagnose(rows, "family-plus-random")["estimable"]
    assert not diagnose([r for r in rows if r[1] == "b"], "family-plus-random")["estimable"]


def test_reserve_family_retains_minimum_after_each_dropout():
    rows = assign(artifacts(), PANEL, mode="reserve-overlap", overlap=1)
    families = {r[1] for r in rows}
    assert len(families) == 3
    for family in families:
        retained = [r for r in rows if r[1] != family]
        assert len({r[1] for r in retained}) == 2
        assert diagnose(retained, "family-plus-random")["estimable"]


def test_invalid_or_incomplete_plan_refuses():
    with pytest.raises(ValueError, match="complete"):
        assign(artifacts()[:-1], PANEL, mode="rotation")
    with pytest.raises(ValueError, match="duplicate"):
        assign(artifacts() + artifacts()[:1], PANEL, mode="frozen")
    with pytest.raises(ValueError, match="evaluator"):
        assign(artifacts(), {"a": "same", "b": "same"}, mode="frozen")
    with pytest.raises(ValueError, match="overlap"):
        assign(artifacts(), PANEL, mode="overlap", overlap=0)


def test_model_interface_alias_and_single_rating_reject():
    rows = assign(artifacts(), PANEL, mode="frozen")
    assert not diagnose([r for r in rows if r[1] == "a"], "fixed-evaluator")["estimable"]
    with pytest.raises(ValueError, match="duplicate"):
        diagnose(rows + rows[:1], "family-plus-random")


def test_no_same_family_sensitivity_never_claims_qualification():
    rows = assign(artifacts(), PANEL, mode="reserve-overlap", overlap=1)
    subset = [r for r in rows if r[0].model.split("/", 1)[0] != r[1]]
    assert diagnose(subset, "family-plus-random")["estimable"]


def test_minimum_workload_recommendations_keep_all_incumbents():
    report = MODULE["compare"](artifacts(), PANEL, 2)
    options = report["options"]
    selected = report["minimum_workload"]
    assert selected["retain_incumbents"] == options[3]["assignment_sha256"]
    assert selected["retain_incumbents_and_family_sensitivity"] == options[-1]["assignment_sha256"]
    assert options[-1]["same_family_excluded"]["minimum_families_met_for_every_artifact"]


def test_minimal_overlap_contains_one_distinct_pair_per_stratum_per_family():
    rows = assign(artifacts(), PANEL, mode="overlap", overlap=1)
    counts = Counter(
        (a.model, a.animal, a.object, f) for a, f, e in rows if e.startswith("advisory-slot:")
    )
    assert set(counts.values()) == {1}
    assert len(counts) == 32


def test_projected_incidence_matches_dense_kernel_reference():
    rows = assign(artifacts(), PANEL, mode="overlap", overlap=1)
    fields = [(a.model, a.animal, a.object, a.interface, a.prompt, f) for a, f, _ in rows]
    levels = [sorted(set(col)) for col in zip(*fields, strict=True)]
    # Independent dummy basis: use each last category as reference instead of first.
    columns = []
    for index, values in enumerate(levels):
        columns.append(
            [np.array([row[index] == v for row in fields], dtype=float) for v in values[:-1]]
        )
    target = np.array(
        [a.animal == "pelican" and a.object == "bicycle" for a, _, _ in rows], dtype=float
    )
    x = np.column_stack(
        [
            np.ones(len(rows)),
            *columns[0],
            *columns[1],
            *columns[2],
            *columns[4],
            *columns[5],
            *[m * i for m in columns[0] for i in columns[3]],
            target,
            *[m * target for m in columns[0]],
        ]
    )
    q = np.linalg.qr(x, mode="reduced")[0]
    p = np.eye(len(rows)) - q @ q.T
    kernels = [p]
    for values in (
        [a.scenario for a, _, _ in rows],
        [a.identity for a, _, _ in rows],
        [e for _, _, e in rows],
    ):
        v = np.array(values)
        kernels.append(p @ (v[:, None] == v[None, :]).astype(float) @ p)
    gram = np.array([[np.sum(a * b) for b in kernels] for a in kernels])
    scale = np.sqrt(np.diag(gram))
    expected = np.linalg.eigvalsh(gram / np.outer(scale, scale))[0]
    assert diagnose(rows, "family-plus-random")[
        "minimum_normalized_gram_eigenvalue"
    ] == pytest.approx(expected, abs=1e-12)
