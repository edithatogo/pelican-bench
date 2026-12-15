"""Public synthetic receipts must preserve provenance, failures and eligibility."""

from __future__ import annotations

import hashlib

import pytest

from pelicanbench.candidate import CandidateFinding, CandidateValidationReport
from pelicanbench.contracts import ContractVerification
from pelicanbench.empirical_nlp import EntityMention, PromptAnnotation, PromptRecord
from pelicanbench.human_study import StageReceipt
from pelicanbench.prospective import ProspectiveCell, ProspectivePilotPlan, ProspectiveStage
from pelicanbench.qualification import (
    JudgeQualificationCell,
    JudgeQualificationResult,
    ModelQualificationCell,
    ModelQualificationResult,
)
from pelicanbench.simon_corpus import SimonAtomCorpus, SimonAtomEntry
from pelicanbench.simulation import SimulationReceipt, SimulationStep

pytestmark = pytest.mark.mutation


def test_contract_export_binds_failed_payload_to_its_own_digest() -> None:
    receipt = ContractVerification(
        "contract:synthetic-response",
        "contract-digest",
        "response",
        False,
        ("$: missing required field",),
        "failed-payload-digest",
    )
    exported = receipt.as_dict()
    assert exported["payload_hash"] == "failed-payload-digest"
    assert exported["payload_hash"] != exported["contract_digest"]
    assert exported["valid"] is False
    assert exported["errors"] == ["$: missing required field"]
    assert exported["side"] == "response"


def test_candidate_finding_export_does_not_downgrade_error() -> None:
    finding = CandidateFinding("error", "synthetic-missing-cell", "one cell is absent")
    assert finding.as_dict() == {
        "severity": "error",
        "code": "synthetic-missing-cell",
        "message": "one cell is absent",
    }


def _candidate(*findings: CandidateFinding) -> CandidateValidationReport:
    return CandidateValidationReport(
        "1.0.0",
        "synthetic",
        2,
        2,
        2,
        1,
        {"panel": 2},
        "task-commitment",
        "design-digest",
        0.5,
        findings,
    )


def test_candidate_eligibility_rejects_an_error_among_warnings() -> None:
    warning = CandidateFinding("warning", "synthetic-advisory", "review remains")
    error = CandidateFinding("error", "synthetic-missing-cell", "one cell is absent")
    assert _candidate().passed is True
    assert _candidate(warning).passed is True
    assert _candidate(warning, error).passed is False


def test_candidate_export_retains_failure_and_task_commitment() -> None:
    exported = _candidate(CandidateFinding("error", "missing", "cell absent")).as_dict()
    assert exported["passed"] is False
    assert exported["findings"][0]["severity"] == "error"
    assert exported["task_commitment"] == "task-commitment"
    assert exported["empirical_exact_prompt_coverage"] == 0.5


def test_prompt_mapping_copies_metadata_and_preserves_text_fallback() -> None:
    metadata = {"admission": "pending"}
    value = {
        "source_id": "synthetic-source",
        "record_id": 17,
        "text": "draw a bird",
        "metadata": metadata,
    }
    record = PromptRecord.from_mapping(value)
    metadata["admission"] = "approved"
    assert record.metadata == {"admission": "pending"}
    assert record.source_id == "synthetic-source"
    assert record.record_id == "17"
    assert record.prompt == "draw a bird"
    assert record.language == "en"
    assert PromptRecord.from_mapping(value | {"prompt": "explicit"}).prompt == "explicit"


def test_prompt_export_preserves_source_identity_and_detaches_metadata() -> None:
    record = PromptRecord("synthetic-source", "record-17", "draw a bird", metadata={"n": 2})
    exported = record.as_dict()
    assert exported["source_id"] == "synthetic-source"
    assert exported["record_id"] == "record-17"
    assert exported["prompt"] == "draw a bird"
    exported["metadata"]["n"] = 99
    assert record.metadata == {"n": 2}


def test_entity_export_retains_the_nonempty_grounded_span() -> None:
    prompt = "a pelican rides"
    exported = EntityMention("animal", "pelican", "pelican", 2, 9).as_dict()
    assert exported["canonical_id"] == "pelican"
    assert exported["start"] == 2
    assert exported["end"] == 9
    assert prompt[exported["start"] : exported["end"]] == exported["surface"]


def test_annotation_export_keeps_mentions_and_unsupported_request_flags() -> None:
    annotation = PromptAnnotation(
        "synthetic-source",
        "record-17",
        "animate a pelican",
        "en",
        ("animate", "a", "pelican"),
        (EntityMention("animal", "pelican", "pelican", 10, 17),),
        (),
        (),
        (),
        (),
        True,
        True,
        False,
        False,
        False,
        False,
    )
    exported = annotation.as_dict()
    assert exported["source_id"] == "synthetic-source"
    assert exported["mentions"] == [
        {
            "entity_type": "animal",
            "canonical_id": "pelican",
            "surface": "pelican",
            "start": 10,
            "end": 17,
        }
    ]
    assert exported["asks_for_animation"] is True


def test_stage_receipt_export_preserves_response_and_predecessor_hashes() -> None:
    exported = StageReceipt(
        "1.0.0",
        "synthetic-assignment",
        "artifact-17",
        "prompt-aware-criteria",
        "response-hash",
        "blind-receipt-hash",
        "current-receipt-hash",
    ).as_dict()
    assert exported["previous_receipt_hash"] == "blind-receipt-hash"
    assert exported["response_hash"] == "response-hash"
    assert exported["receipt_hash"] == "current-receipt-hash"
    assert exported["stage"] == "prompt-aware-criteria"


def _prospective_cell() -> ProspectiveCell:
    return ProspectiveCell(
        "cell-17",
        "stage-1",
        "cohort-1",
        "panel-1",
        "task-17",
        "scenario-17",
        "prompt-17",
        "model-1",
        2,
        4217,
        "qualification-required",
    )


def _prospective_stage() -> ProspectiveStage:
    return ProspectiveStage("stage-1", "cohort-1", "panel-1", 1, 1, 2, 0, 2)


def test_prospective_cell_export_does_not_promote_unqualified_execution() -> None:
    exported = _prospective_cell().as_dict()
    assert exported["status"] == "qualification-required"
    assert exported["prompt_id"] == "prompt-17"
    assert exported["seed"] == 4217
    assert exported["replicate"] == 2


def test_prospective_stage_export_retains_unready_denominator() -> None:
    exported = _prospective_stage().as_dict()
    assert exported["qualification_required_cell_count"] == 2
    assert exported["ready_cell_count"] == 0
    assert exported["cell_count"] == 2


def test_prospective_summary_keeps_stage_gates_and_omits_individual_cells() -> None:
    plan = ProspectivePilotPlan(
        "1.0.0",
        "synthetic-time",
        "identity-commitment",
        "task-set-hash",
        "registry-hash",
        2,
        1,
        1,
        2,
        0,
        2,
        (_prospective_stage(),),
        (_prospective_cell(),),
    )
    exported = plan.summary()
    assert "cells" not in exported
    assert exported["stages"][0]["stage_id"] == "stage-1"
    assert exported["stages"][0]["qualification_required_cell_count"] == 2
    assert exported["task_set_hash"] == "task-set-hash"
    assert exported["model_registry_hash"] == "registry-hash"


def test_model_cell_export_keeps_exact_seed_and_planned_status() -> None:
    exported = ModelQualificationCell("cell-17", "model-1", "task-17", "panel-1", 4217).as_dict()
    assert exported["seed"] == 4217
    assert exported["status"] == "planned"
    assert exported["cell_id"] == "cell-17"
    assert exported["task_id"] == "task-17"


def test_model_result_export_cannot_turn_a_failed_gate_into_qualification() -> None:
    result = ModelQualificationResult(
        "model-1",
        6,
        5,
        5 / 6,
        5 / 6,
        5 / 6,
        4 / 6,
        1 / 6,
        {"retention": False},
        False,
    )
    exported = result.as_dict()
    assert exported["qualified"] is False
    assert exported["expected_cells"] == 6
    assert exported["retained_cells"] == 5
    assert exported["gate_results"] == {"retention": False}
    exported["gate_results"]["retention"] = True
    assert result.gate_results == {"retention": False}


def test_judge_cell_export_keeps_artifact_distinct_from_canary_identity() -> None:
    exported = JudgeQualificationCell(
        "cell-17", "judge-1", "family-1", "blind", "canary-1", "artifact-17"
    ).as_dict()
    assert exported["artifact_id"] == "artifact-17"
    assert exported["canary_id"] == "canary-1"
    assert exported["artifact_id"] != exported["canary_id"]
    assert exported["role"] == "blind"


def test_judge_result_export_keeps_technical_and_empirical_gates_distinct() -> None:
    exported = JudgeQualificationResult(
        "judge-1",
        "blind",
        6,
        1.0,
        1.0,
        1.0,
        0.0,
        1.0,
        None,
        False,
        True,
        False,
        "technical-only",
    ).as_dict()
    assert exported["technical_gates_passed"] is True
    assert exported["empirical_gate_passed"] is False
    assert exported["human_agreement_threshold_met"] is False
    assert exported["mean_human_agreement"] is None
    assert exported["evidence_status"] == "technical-only"


def _metadata_entry() -> SimonAtomEntry:
    return SimonAtomEntry(
        "synthetic-feed",
        "record-17",
        "entry-17",
        "synthetic metadata title",
        None,
        "https://example.invalid/entry-17",
        "2000-01-01",
        None,
        ("synthetic",),
        True,
        "opaque-content-hash",
        None,
    )


def test_metadata_entry_export_does_not_invent_permission_to_copy_content() -> None:
    exported = _metadata_entry().as_dict()
    assert exported["content_text"] is None
    assert exported["content_present"] is True
    assert exported["content_sha256"] == "opaque-content-hash"
    assert exported["record_id"] == "record-17"


def test_metadata_corpus_summary_keeps_rights_and_export_state() -> None:
    summary = SimonAtomCorpus(
        "1.0.0",
        "synthetic-feed",
        "synthetic title",
        "https://example.invalid/feed",
        "link-only",
        False,
        1,
        (_metadata_entry(),),
    ).summary()
    assert summary["rights_status"] == "link-only"
    assert summary["content_exported"] is False
    assert summary["entry_count"] == 1
    assert (
        summary["entries_sha256"]
        == "sha256:" + hashlib.sha256(b"record-17\topaque-content-hash").hexdigest()
    )


def _failed_step() -> SimulationStep:
    return SimulationStep(
        3,
        {"type": "delete", "id": "missing"},
        {"type": "noop"},
        "observation-hash",
        -0.25,
        "missing element",
    )


def test_simulation_step_export_preserves_requested_and_executed_actions() -> None:
    exported = _failed_step().as_dict()
    assert exported["requested_action"] == {"type": "delete", "id": "missing"}
    assert exported["executed_action"] == {"type": "noop"}
    assert exported["error"] == "missing element"
    assert exported["reward"] == -0.25
    assert exported["observation_hash"] == "observation-hash"


def test_simulation_receipt_export_retains_errors_and_excludes_self_hash_on_request() -> None:
    receipt = SimulationReceipt(
        "1.0.0", 4217, (_failed_step(),), "final-state-hash", "final-svg-hash", 1, "receipt-hash"
    )
    exported = receipt.as_dict()
    assert exported["error_count"] == 1
    assert exported["steps"][0]["error"] == "missing element"
    assert exported["receipt_hash"] == "receipt-hash"
    assert exported["final_svg_hash"] == "final-svg-hash"
    unsigned = receipt.as_dict(include_receipt_hash=False)
    assert "receipt_hash" not in unsigned
    assert unsigned == {key: value for key, value in exported.items() if key != "receipt_hash"}
