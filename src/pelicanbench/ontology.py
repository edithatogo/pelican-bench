"""Ontology loading, validation, abstraction, JSON-LD export and scene composition."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

FEATURE_TIERS = {
    "necessary",
    "diagnostic",
    "common",
    "optional",
    "style-dependent",
    "prohibited",
}
MAX_ONTOLOGY_BYTES = 1024 * 1024
MAX_ONTOLOGY_ENTRIES = 4096
MAX_IDENTIFIER_LENGTH = 256
MAX_JSON_DEPTH = 64


def _identifier(value: Any, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > MAX_IDENTIFIER_LENGTH
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        raise ValueError(f"{label} requires a non-empty bounded string identifier")
    return value


def _array(value: Any, label: str) -> list[Any] | tuple[Any, ...]:
    if not isinstance(value, (list, tuple)):
        raise TypeError(f"{label} must be an array")
    if len(value) > MAX_ONTOLOGY_ENTRIES:
        raise ValueError(f"{label} exceeds the ontology entry limit")
    return value


def _index_rows(value: Any, label: str) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for item in _array(value, label):
        if not isinstance(item, dict):
            raise TypeError(f"{label} entries must be objects")
        identifier = _identifier(item.get("id"), label)
        if identifier in rows:
            raise ValueError(f"{label} require unique identifiers")
        rows[identifier] = dict(item)
    return rows


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, child in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON member {key!r}")
        value[key] = child
    return value


@dataclass(frozen=True, slots=True)
class Ontology:
    ontology_id: str
    version: str
    concepts: dict[str, dict[str, Any]]
    relations: dict[str, dict[str, Any]]
    competency_questions: tuple[dict[str, Any], ...]

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> Ontology:
        if not isinstance(value, dict):
            raise TypeError("ontology root must be an object")
        result = cls(
            _identifier(value.get("id"), "ontology"),
            _identifier(value.get("version"), "ontology version"),
            _index_rows(value.get("concepts", []), "concepts"),
            _index_rows(value.get("relations", []), "relations"),
            tuple(
                _index_rows(value.get("competency_questions", []), "competency questions").values()
            ),
        )
        result.validate()
        return result

    @classmethod
    def load(cls, path: str | Path) -> Ontology:
        with Path(path).open("rb") as handle:
            payload = handle.read(MAX_ONTOLOGY_BYTES + 1)
        if len(payload) > MAX_ONTOLOGY_BYTES:
            raise ValueError("ontology exceeds the byte limit")
        try:
            value = json.loads(payload, object_pairs_hook=_unique_json_object)
        except RecursionError as exc:
            raise ValueError("ontology JSON nesting exceeds the parser limit") from exc
        pending = [(value, 0)]
        while pending:
            child, depth = pending.pop()
            if depth > MAX_JSON_DEPTH:
                raise ValueError("ontology JSON nesting exceeds the depth limit")
            if isinstance(child, dict):
                pending.extend((item, depth + 1) for item in child.values())
            elif isinstance(child, list):
                pending.extend((item, depth + 1) for item in child)
        return cls.from_dict(value)

    def validate(self) -> None:
        _identifier(self.ontology_id, "ontology")
        _identifier(self.version, "ontology version")
        for name, collection in (("concepts", self.concepts), ("relations", self.relations)):
            if len(collection) > MAX_ONTOLOGY_ENTRIES:
                raise ValueError(f"{name} exceeds the ontology entry limit")
            for identifier, item in collection.items():
                _identifier(identifier, name)
                if not isinstance(item, dict) or item.get("id") != identifier:
                    raise ValueError(f"{name} keys must match object identifiers")
                for feature in _array(item.get("required_features", []), "required features"):
                    _identifier(feature, "feature")
        for concept_id, concept in self.concepts.items():
            parent = concept.get("parent")
            if parent is not None:
                _identifier(parent, "parent")
                if parent not in self.concepts:
                    raise ValueError(f"unknown parent {parent!r} for {concept_id!r}")
            requirements = _array(concept.get("feature_requirements", []), "feature requirements")
            features: set[str] = set()
            for requirement in requirements:
                if not isinstance(requirement, dict):
                    raise TypeError("feature requirements must be objects")
                feature = _identifier(requirement.get("feature"), "feature")
                if feature in features:
                    raise ValueError(
                        f"feature requirements need unique features for {concept_id!r}"
                    )
                features.add(feature)
                tier = requirement.get("tier")
                if not isinstance(tier, str) or tier not in FEATURE_TIERS:
                    raise ValueError(f"unknown feature tier {tier!r} for {concept_id!r}")
        for relation_id, relation in self.relations.items():
            inverse = relation.get("inverse")
            if inverse is not None:
                _identifier(inverse, "inverse")
                if inverse not in self.relations:
                    raise ValueError(f"unknown inverse {inverse!r} for {relation_id!r}")
            for object_class in _array(
                relation.get("allowed_object_classes", []), "object classes"
            ):
                _identifier(object_class, "object class")
        _index_rows(self.competency_questions, "competency questions")
        self._assert_acyclic()

    def _assert_acyclic(self) -> None:
        visited: set[str] = set()
        for node in self.concepts:
            if node in visited:
                continue
            visiting: set[str] = set()
            current: str | None = node
            while current is not None and current not in visited:
                if current in visiting:
                    raise ValueError(f"ontology inheritance cycle at {current}")
                visiting.add(current)
                current = self.concepts[current].get("parent")
            visited.update(visiting)

    def ancestors(self, concept_id: str) -> tuple[str, ...]:
        if concept_id not in self.concepts:
            raise KeyError(concept_id)
        output: list[str] = []
        seen = {concept_id}
        current = self.concepts[concept_id].get("parent")
        while current is not None:
            if current in seen:
                raise ValueError(f"ontology inheritance cycle at {current}")
            seen.add(current)
            output.append(str(current))
            current = self.concepts[str(current)].get("parent")
        return tuple(output)

    def required_feature_profile(self, concept_id: str) -> dict[str, str]:
        lineage = (*reversed(self.ancestors(concept_id)), concept_id)
        output: dict[str, str] = {}
        for item in lineage:
            concept = self.concepts[item]
            for feature in concept.get("required_features", []):
                output.setdefault(str(feature), "necessary")
            for requirement in concept.get("feature_requirements", []):
                output[str(requirement["feature"])] = str(requirement["tier"])
        return output

    def required_features(self, concept_id: str) -> tuple[str, ...]:
        profile = self.required_feature_profile(concept_id)
        return tuple(
            feature for feature, tier in profile.items() if tier in {"necessary", "diagnostic"}
        )

    def is_a(self, concept_id: str, parent_id: str) -> bool:
        return concept_id == parent_id or parent_id in self.ancestors(concept_id)

    def to_jsonld(self) -> dict[str, Any]:
        """Export a lightweight interoperable view without changing normative JSON."""

        base = "https://w3id.org/pelicanbench/ontology/"
        graph: list[dict[str, Any]] = []
        for concept_id, concept in self.concepts.items():
            node: dict[str, Any] = {
                "@id": f"{base}{self.ontology_id}/{concept_id}",
                "@type": "pb:Concept",
                "pb:identifier": concept_id,
                "rdfs:label": concept.get("label", concept_id),
            }
            if concept.get("parent"):
                node["rdfs:subClassOf"] = {"@id": f"{base}{self.ontology_id}/{concept['parent']}"}
            profile = self.required_feature_profile(concept_id)
            if profile:
                node["pb:featureRequirement"] = [
                    {"pb:feature": feature, "pb:tier": tier}
                    for feature, tier in sorted(profile.items())
                ]
            graph.append(node)
        for relation_id, relation in self.relations.items():
            graph.append(
                {
                    "@id": f"{base}{self.ontology_id}/relation/{relation_id}",
                    "@type": "pb:Relation",
                    "pb:identifier": relation_id,
                    "rdfs:label": relation.get("label", relation_id),
                    "pb:requiredFeature": relation.get("required_features", []),
                }
            )
        return {
            "@context": {
                "pb": "https://w3id.org/pelicanbench/ontology#",
                "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
            },
            "@id": f"{base}{self.ontology_id}",
            "@type": "pb:Ontology",
            "pb:version": self.version,
            "@graph": graph,
        }


def merge_ontologies(
    ontologies: Iterable[Ontology],
    *,
    ontology_id: str,
    version: str,
) -> Ontology:
    concepts: dict[str, dict[str, Any]] = {}
    relations: dict[str, dict[str, Any]] = {}
    questions: list[dict[str, Any]] = []
    for ontology in ontologies:
        for key, value in ontology.concepts.items():
            if key in concepts and concepts[key] != value:
                raise ValueError(f"conflicting concept {key}")
            concepts[key] = value
        for key, value in ontology.relations.items():
            if key in relations and relations[key] != value:
                raise ValueError(f"conflicting relation {key}")
            relations[key] = value
        questions.extend(ontology.competency_questions)
    result = Ontology(ontology_id, version, concepts, relations, tuple(questions))
    result.validate()
    return result


def compose_scene(
    animal: Ontology,
    mobile: Ontology,
    interface: Ontology,
    *,
    animal_id: str,
    mobile_id: str,
    relation_id: str,
) -> dict[str, Any]:
    if animal_id not in animal.concepts:
        raise KeyError(animal_id)
    if mobile_id not in mobile.concepts:
        raise KeyError(mobile_id)
    if relation_id not in interface.relations:
        raise KeyError(relation_id)
    relation = interface.relations[relation_id]
    allowed = set(relation.get("allowed_object_classes", []))
    object_class = mobile.concepts[mobile_id].get("class")
    if allowed and object_class not in allowed:
        raise ValueError(f"{relation_id} is not compatible with object class {object_class}")
    return {
        "animal": animal_id,
        "mobile_object": mobile_id,
        "relation": relation_id,
        "required_animal_features": animal.required_features(animal_id),
        "required_object_features": mobile.required_features(mobile_id),
        "required_interface_features": tuple(relation.get("required_features", [])),
        "animal_feature_profile": animal.required_feature_profile(animal_id),
        "object_feature_profile": mobile.required_feature_profile(mobile_id),
    }


@dataclass(frozen=True, slots=True)
class CompetencyCaseResult:
    case_id: str
    expected_compatible: bool
    observed_compatible: bool
    passed: bool
    error: str | None = None


def evaluate_competency_cases(
    animal: Ontology,
    mobile: Ontology,
    interface: Ontology,
    cases: Iterable[dict[str, Any]],
) -> tuple[CompetencyCaseResult, ...]:
    """Execute ontology compatibility competency cases.

    The function validates logical compatibility only. The natural-language question list
    remains a review aid and does not affect the observed result. Unknown references
    are invalid cases, not evidence of logical incompatibility.
    """

    output: list[CompetencyCaseResult] = []
    seen: set[str] = set()
    for case in cases:
        if len(output) >= MAX_ONTOLOGY_ENTRIES:
            raise ValueError("competency cases exceed the ontology entry limit")
        if not isinstance(case, dict):
            raise TypeError("competency cases must be objects")
        case_id = _identifier(case.get("id"), "competency case")
        if case_id in seen:
            raise ValueError("competency cases require unique non-empty identifiers")
        seen.add(case_id)
        expected = case.get("expected_compatible")
        if not isinstance(expected, bool):
            raise ValueError("expected_compatible must be a boolean")
        animal_id = _identifier(case.get("animal"), "animal")
        mobile_id = _identifier(case.get("mobile_object"), "mobile object")
        relation_id = _identifier(case.get("relation"), "relation")
        for label, identifier, definitions in (
            ("animal", animal_id, animal.concepts),
            ("mobile object", mobile_id, mobile.concepts),
            ("relation", relation_id, interface.relations),
        ):
            if identifier not in definitions:
                raise ValueError(f"unknown {label} identifier {identifier!r}")
        error: str | None = None
        try:
            compose_scene(
                animal,
                mobile,
                interface,
                animal_id=animal_id,
                mobile_id=mobile_id,
                relation_id=relation_id,
            )
            observed = True
        except ValueError as exc:
            observed = False
            error = str(exc)
        output.append(
            CompetencyCaseResult(
                case_id=case_id,
                expected_compatible=expected,
                observed_compatible=observed,
                passed=observed == expected,
                error=error,
            )
        )
    if not output:
        raise ValueError("competency cases must not be empty")
    return tuple(output)


def abstract_specialised_ontology(
    value: dict[str, Any],
    *,
    new_id: str,
    parent_mapping: dict[str, str],
) -> dict[str, Any]:
    """Create a reviewable candidate abstraction; never mutate normative ontologies."""

    output = {
        "id": new_id,
        "version": "candidate-1",
        "status": "candidate-human-review-required",
        "concepts": [],
        "relations": value.get("relations", []),
        "competency_questions": value.get("competency_questions", []),
    }
    seen: set[str] = set()
    for concept in value.get("concepts", []):
        target = parent_mapping.get(concept["id"], concept["id"])
        if target in seen:
            continue
        seen.add(target)
        candidate = {**concept, "id": target}
        if candidate.get("parent") in parent_mapping:
            candidate["parent"] = parent_mapping[candidate["parent"]]
        output["concepts"].append(candidate)
    return output
