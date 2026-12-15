from __future__ import annotations

import pytest

from pelicanbench.taskgen import generate_design_tasks

pytestmark = pytest.mark.edge


def design(**changes):
    entry = {
        "id": "synthetic-boundary",
        "animal": "pelican",
        "mobile_object": "bicycle",
        "relation": "rides_on",
        "public": False,
    }
    entry.update(changes)
    return {"release": "synthetic-test", "include_heritage": False, "scenarios": [entry]}


@pytest.mark.parametrize("value", ["false", "true", 0, 1, None, {}])
def test_design_visibility_is_not_coerced_to_public(grammar, value):
    with pytest.raises(ValueError, match=r"public.*boolean"):
        generate_design_tasks(grammar, design(public=value), seed=1)


@pytest.mark.parametrize("value", ["false", 0, None])
def test_heritage_inclusion_flag_is_explicit(grammar, value):
    specification = design()
    specification["include_heritage"] = value
    with pytest.raises(ValueError, match=r"include_heritage.*boolean"):
        generate_design_tasks(grammar, specification, seed=1)


def test_explicit_nonpublic_design_remains_nonpublic(grammar):
    task = generate_design_tasks(grammar, design(), seed=1)[0]
    assert task.public is False
    public = generate_design_tasks(grammar, design(public=True), seed=1)[0]
    assert public.public is True
    assert public.task_id == task.task_id
    assert public.prompt == task.prompt
