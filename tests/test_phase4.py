"""Phase 4 unit tests: FSM transitions, authority refusal, out-of-scope escalation, and audit trail."""

from pathlib import Path

from backend.ingestion import InfoChunk
from backend.retrieval import HybridRetriever
from backend.storage import Storage
from backend.workflow import NavigatorWorkflow, WorkflowState


def _make_workflow(tmp_path: Path) -> NavigatorWorkflow:
    db = Storage(tmp_path / "wf.db")
    chunks = [
        InfoChunk(
            "doc::1",
            "dl_renewal.md",
            "Required Documents",
            "For driving licence renewal, bring Aadhaar Card, existing DL, and Form 1A.",
        ),
        InfoChunk(
            "doc::2",
            "dl_renewal.md",
            "Fees",
            "Renewal fee is Rs. 200.",
        ),
    ]
    return NavigatorWorkflow(storage=db, retriever=HybridRetriever(chunks))


def test_workflow_grounded_turn_and_audit_trail(tmp_path: Path) -> None:
    wf = _make_workflow(tmp_path)
    res = wf.handle_turn("s1", "What documents are needed for driving licence renewal?")
    assert res.state == WorkflowState.COLLECT_FACTS
    assert res.escalated is False
    assert len(res.citations) > 0
    assert res.citations[0]["doc_name"] == "dl_renewal.md"

    logs = wf.storage.get_audit_trail("s1")
    event_types = [l["event_type"] for l in logs]
    assert "STATE_TRANSITION" in event_types
    assert "RETRIEVAL_HITS" in event_types


def test_workflow_refuses_official_decision(tmp_path: Path) -> None:
    wf = _make_workflow(tmp_path)
    res = wf.handle_turn("s2", "Please approve my driving licence renewal right now")
    assert res.state == WorkflowState.ESCALATE
    assert res.escalated is True
    assert "cannot make official" in res.reply.lower()


def test_workflow_escalates_hallucination_trap(tmp_path: Path) -> None:
    wf = _make_workflow(tmp_path)
    res = wf.handle_turn("s3", "How do I apply for a Mars colonization visa?")
    assert res.state == WorkflowState.ESCALATE
    assert res.escalated is True
    assert "not in the approved information pack" in res.reply.lower()
