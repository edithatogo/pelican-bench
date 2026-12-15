from __future__ import annotations

import json
from pathlib import Path

import pytest

from pelicanbench import ontology as ontology_module
from pelicanbench.ontology import Ontology, evaluate_competency_cases

pytestmark = pytest.mark.edge


def _ontology(**changes):
    return {"id": "boundary", "version": "1", "concepts": [{"id": "root"}], **changes}


@pytest.mark.parametrize("collection", ["concepts", "relations", "competency_questions"])
def test_duplicate_identifiers_cannot_silently_replace_definitions(collection):
    value = _ontology(**{collection: [{"id": "duplicate"}, {"id": "duplicate"}]})
    with pytest.raises(ValueError, match="unique"):
        Ontology.from_dict(value)


@pytest.mark.parametrize("identifier", ["", " ", " padded", "line\nbreak", 1, True, None])
def test_identifiers_are_nonempty_strings_without_coercion(identifier):
    with pytest.raises(ValueError, match="identifier"):
        Ontology.from_dict(_ontology(concepts=[{"id": identifier}]))


@pytest.mark.parametrize("collection", ["concepts", "relations", "competency_questions"])
@pytest.mark.parametrize("rows", [None, "not-a-list", {"id": "root"}, ["not-an-object"]])
def test_malformed_collections_fail_with_an_explicit_error(collection, rows):
    with pytest.raises((TypeError, ValueError), match=r"object|array"):
        Ontology.from_dict(_ontology(**{collection: rows}))


def test_duplicate_json_members_are_rejected_before_loading(tmp_path: Path):
    path = tmp_path / "duplicate.json"
    path.write_text(
        '{"id":"x","version":"1","concepts":[{"id":"a","id":"b"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate JSON"):
        Ontology.load(path)


def test_deep_inheritance_is_iterative_and_preserves_feature_profiles():
    # A forward-referencing chain used to exhaust Python's recursion limit.
    nodes = [{"id": f"c{index}", "parent": f"c{index + 1}"} for index in range(2000)]
    nodes.append({"id": "c2000", "required_features": ["body"]})
    ontology = Ontology.from_dict(_ontology(concepts=nodes))
    assert len(ontology.ancestors("c0")) == 2000
    assert ontology.required_feature_profile("c0") == {"body": "necessary"}


def test_deep_cycle_raises_a_contract_error_instead_of_recursion_error():
    nodes = [{"id": f"c{index}", "parent": f"c{index + 1}"} for index in range(2000)]
    nodes.append({"id": "c2000", "parent": "c0"})
    with pytest.raises(ValueError, match="cycle"):
        Ontology.from_dict(_ontology(concepts=nodes))


@pytest.mark.parametrize("expected", ["false", "true", 0, 1, None, [], {}])
def test_competency_expectation_must_be_a_boolean(root: Path, expected):
    animal = Ontology.load(root / "benchmark/ontologies/animal.json")
    mobile = Ontology.load(root / "benchmark/ontologies/mobile-object.json")
    interface = Ontology.load(root / "benchmark/ontologies/interface.json")
    case = {
        "id": "case",
        "animal": "pelican",
        "mobile_object": "bicycle",
        "relation": "rides_on",
        "expected_compatible": expected,
    }
    with pytest.raises(ValueError, match="boolean"):
        evaluate_competency_cases(animal, mobile, interface, [case])


@pytest.mark.parametrize("missing", ["animal", "mobile_object", "relation"])
def test_missing_competency_field_is_not_a_successful_negative_case(root: Path, missing):
    animal = Ontology.load(root / "benchmark/ontologies/animal.json")
    mobile = Ontology.load(root / "benchmark/ontologies/mobile-object.json")
    interface = Ontology.load(root / "benchmark/ontologies/interface.json")
    case = {
        "id": "case",
        "animal": "pelican",
        "mobile_object": "bicycle",
        "relation": "rides_on",
        "expected_compatible": False,
    }
    del case[missing]
    with pytest.raises(ValueError, match="identifier"):
        evaluate_competency_cases(animal, mobile, interface, [case])


@pytest.mark.parametrize("field", ["animal", "mobile_object", "relation"])
@pytest.mark.parametrize("expected", [False, True])
def test_unknown_competency_reference_is_not_a_logical_result(root: Path, field, expected):
    animal = Ontology.load(root / "benchmark/ontologies/animal.json")
    mobile = Ontology.load(root / "benchmark/ontologies/mobile-object.json")
    interface = Ontology.load(root / "benchmark/ontologies/interface.json")
    case = {
        "id": "case",
        "animal": "pelican",
        "mobile_object": "bicycle",
        "relation": "passenger_in",
        "expected_compatible": expected,
        field: "missing-id",
    }
    with pytest.raises(ValueError, match=r"unknown .*missing-id"):
        evaluate_competency_cases(animal, mobile, interface, [case])


def test_valid_negative_competency_case_is_still_evaluated(root: Path):
    animal = Ontology.load(root / "benchmark/ontologies/animal.json")
    mobile = Ontology.load(root / "benchmark/ontologies/mobile-object.json")
    interface = Ontology.load(root / "benchmark/ontologies/interface.json")
    cases = json.loads((root / "benchmark/ontology-tests/competency-cases.json").read_text())[
        "cases"
    ]
    results = evaluate_competency_cases(animal, mobile, interface, cases)
    assert len(results) == 4
    assert all(result.passed for result in results)
    assert sum(not result.observed_compatible for result in results) == 2


def test_file_byte_and_json_nesting_budgets_are_enforced(tmp_path: Path, monkeypatch):
    path = tmp_path / "ontology.json"
    path.write_bytes(b" " * 17)
    monkeypatch.setattr(ontology_module, "MAX_ONTOLOGY_BYTES", 16)
    with pytest.raises(ValueError, match="byte limit"):
        Ontology.load(path)
    monkeypatch.setattr(ontology_module, "MAX_ONTOLOGY_BYTES", 10000)
    path.write_text("[" * 2000 + "0" + "]" * 2000)
    with pytest.raises(ValueError, match="nesting"):
        Ontology.load(path)
    path.write_text("[]")
    with pytest.raises(TypeError, match="root"):
        Ontology.load(path)


def test_collection_and_identifier_limits(monkeypatch):
    monkeypatch.setattr(ontology_module, "MAX_ONTOLOGY_ENTRIES", 2)
    with pytest.raises(ValueError, match="entry limit"):
        Ontology.from_dict(_ontology(concepts=[{"id": f"c{i}"} for i in range(3)]))
    direct = Ontology("direct", "1", {f"c{i}": {"id": f"c{i}"} for i in range(3)}, {}, ())
    with pytest.raises(ValueError, match="entry limit"):
        direct.validate()
    with pytest.raises(ValueError, match="identifier"):
        Ontology.from_dict(_ontology(id="x" * 257))


@pytest.mark.parametrize(
    "concept",
    [
        {"id": "root", "parent": []},
        {"id": "root", "required_features": "body"},
        {"id": "root", "required_features": [None]},
        {"id": "root", "feature_requirements": ["feature"]},
        {"id": "root", "feature_requirements": [{"feature": "body", "tier": []}]},
        {"id": "root", "feature_requirements": [{"feature": "body", "tier": "invalid"}]},
        {"id": "root", "feature_requirements": [{"feature": "body", "tier": "necessary"}] * 2},
    ],
)
def test_malformed_feature_and_parent_contracts_fail_explicitly(concept):
    with pytest.raises((ValueError, TypeError)):
        Ontology.from_dict(_ontology(concepts=[concept]))


def test_direct_constructor_validation_and_mutated_cycle_do_not_hang():
    mismatch = Ontology("x", "1", {"a": {"id": "b"}}, {}, ())
    with pytest.raises(ValueError, match="match"):
        mismatch.validate()
    ontology = Ontology.from_dict(_ontology())
    ontology.concepts["root"]["parent"] = "root"
    with pytest.raises(ValueError, match="cycle"):
        ontology.ancestors("root")


def test_empty_malformed_duplicate_and_unbounded_competency_cases(monkeypatch):
    ontology = Ontology.from_dict(_ontology(relations=[{"id": "known"}]))
    with pytest.raises(ValueError, match="empty"):
        evaluate_competency_cases(ontology, ontology, ontology, [])
    with pytest.raises(TypeError, match="objects"):
        evaluate_competency_cases(ontology, ontology, ontology, ["bad"])
    case = {
        "id": "x",
        "animal": "root",
        "mobile_object": "root",
        "relation": "known",
        "expected_compatible": True,
    }
    with pytest.raises(ValueError, match="unique"):
        evaluate_competency_cases(ontology, ontology, ontology, [case, case])
    monkeypatch.setattr(ontology_module, "MAX_ONTOLOGY_ENTRIES", 1)
    with pytest.raises(ValueError, match="entry limit"):
        evaluate_competency_cases(ontology, ontology, ontology, [case, {**case, "id": "y"}])
