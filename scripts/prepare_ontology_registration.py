#!/usr/bin/env python3
"""Prepare unchanged ontology exports and an unsubmitted w3id resolver proposal.

All checks are local. This is a bounded trace of this proposal's two plain
rewrite rules, not Apache execution, expert review or live resolver evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from pelicanbench.interoperability import load_ontology_interoperability_profile
from pelicanbench.io import canonical_json
from pelicanbench.ontology import Ontology

SOURCES = (
    "animal.json",
    "bicycle.json",
    "interface.json",
    "mobile-object.json",
    "pelican-bicycle.json",
    "pelican.json",
    "tuk-tuk.json",
)
TARGET_PLACEHOLDER = "@REVIEWED_ONTOLOGY_DOCUMENT_URL@"
IDENTIFIER_ROOT = "https://w3id.org/pelicanbench/"


def trace_redirect(template: str, uri: str) -> tuple[int, str] | None:
    """Hand-trace the proposal's plain, relative rules; do not emulate Apache."""
    if len(template.encode()) > 8192:
        raise ValueError("resolver template exceeds byte bound")
    directives = [
        line.strip()
        for line in template.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not directives or directives.pop(0) != "RewriteEngine on":
        raise ValueError("resolver template needs RewriteEngine on")
    rules = []
    for line in directives:
        fields = line.split()
        if len(fields) != 4 or fields[0] != "RewriteRule":
            raise ValueError("only plain RewriteRule lines with compact flags are supported")
        _, pattern, target, flags = fields
        match = re.fullmatch(r"\[R=(302|303),L\]", flags)
        if match is None:
            raise ValueError("resolver flags must be [R=302,L] or [R=303,L]")
        if target not in {"https://github.com/edithatogo/pelican-bench", TARGET_PLACEHOLDER}:
            raise ValueError("resolver proposal contains an unreviewed target")
        rules.append((re.compile(pattern), int(match[1]), target))
    if len(rules) != 2:
        raise ValueError("resolver proposal requires exactly two plain rules")
    parsed = urlsplit(uri)
    if parsed.scheme != "https" or parsed.netloc != "w3id.org":
        return None
    prefix = "/pelicanbench/"
    if not parsed.path.startswith(prefix):
        return None
    relative = parsed.path[len(prefix) :]
    for pattern, status, target in rules:
        if pattern.fullmatch(relative):
            return status, target
    return None


def prepare(root: Path, output: Path) -> dict[str, Any]:
    if output.exists():
        raise FileExistsError("registration preparation requires a new directory")
    profile_path = root / "benchmark/ontologies/interoperability-profile.json"
    profile = load_ontology_interoperability_profile(profile_path)
    if (
        profile.namespace != IDENTIFIER_ROOT + "ontology#"
        or profile.namespace_status != "registration-planned"
        or profile.registration_target != "github:edithatogo/w3id.org"
    ):
        raise ValueError("review the changed namespace policy before preparing a proposal")
    template_path = root / "docs/namespace-registration/identifier.htaccess.template"
    template = template_path.read_text(encoding="utf-8")
    documents, sources = [], []
    identifiers = {IDENTIFIER_ROOT, profile.namespace, IDENTIFIER_ROOT + "ontology"}
    for name in SOURCES:
        path = root / "benchmark/ontologies" / name
        source_bytes = path.read_bytes()
        document = Ontology.load(path).to_jsonld()
        if path.read_bytes() != source_bytes:
            raise ValueError("ontology source changed during proposal preparation")
        documents.append(document)
        sources.append(
            {
                "path": path.relative_to(root).as_posix(),
                "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
                "export_sha256": hashlib.sha256(
                    canonical_json(document).encode("utf-8")
                ).hexdigest(),
                "version": document["pb:version"],
            }
        )
        identifiers.add(document["@id"])
        identifiers.update(node["@id"] for node in document["@graph"])
    traces = []
    for identifier in sorted(identifiers):
        expected = (
            (302, "https://github.com/edithatogo/pelican-bench")
            if identifier == IDENTIFIER_ROOT
            else (303, TARGET_PLACEHOLDER)
        )
        observed = trace_redirect(template, identifier)
        if observed != expected:
            raise ValueError(
                f"resolver proposal does not route an existing identifier: {identifier}"
            )
        traces.append({"uri": identifier, "status": observed[0], "target": observed[1]})
    export_bytes = (json.dumps(documents, sort_keys=True, indent=2) + "\n").encode()
    payloads = {
        "target/ontology.jsonld": export_bytes,
        "registration/ids/pelicanbench/.htaccess.template": template.encode(),
        "registration/ids/pelicanbench/README.md": (
            root / "docs/namespace-registration/identifier-README.md"
        ).read_bytes(),
    }
    result = {
        "schema_version": "ontology-registration-preparation-v1",
        "status": "prepared-unsubmitted-target-review-required",
        "evidence_level": "E2",
        "namespace": profile.namespace,
        "namespace_status": profile.namespace_status,
        "registration_target": profile.registration_target,
        "upstream_repository": "perma-id/w3id.org",
        "upstream_directory": "ids/pelicanbench",
        "source_records": sources,
        "profile_sha256": hashlib.sha256(profile_path.read_bytes()).hexdigest(),
        "licence_source_sha256": hashlib.sha256((root / "LICENSE").read_bytes()).hexdigest(),
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "files": [
            {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
            for path, data in sorted(payloads.items())
        ],
        "trace_cases": traces,
        "registered": False,
        "expert_review_complete": False,
        "apache_executed": False,
        "target_availability_verified": False,
        "target_media_type_verified": False,
        "remaining_acceptance": [
            "Review the ontology document licence and immutable version/target policy.",
            "Host the reviewed document and verify HTTPS, exact bytes and application/ld+json.",
            "Replace the target placeholder, rename .htaccess.template and run upstream checks.",
            "Exercise the redirect rules in real Apache and retain the observed responses.",
            "Obtain upstream registration and independently verify the live resolver.",
            "Complete expert feature-tier review, human annotation validation and operational acceptance.",
        ],
    }
    output.mkdir(parents=True)
    for relative, payload in payloads.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    (output / "manifest.json").write_text(
        json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.root, args.output)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
