"""Explicit Finite State Machine (FSM) for the Citizen Service Navigator."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

from backend.nlu import IntentExtraction, extract_intent
from backend.retrieval import HybridRetriever, RetrievalHit
from backend.storage import Storage


class WorkflowState(str, Enum):
    """Explicit states in the citizen service navigation journey."""

    LISTEN = "LISTEN"
    UNDERSTAND = "UNDERSTAND"
    IDENTIFY_PATHWAY = "IDENTIFY_PATHWAY"
    COLLECT_FACTS = "COLLECT_FACTS"
    CHECK_MISSING = "CHECK_MISSING"
    CHECKLIST = "CHECKLIST"
    SUMMARY_OR_REFERRAL = "SUMMARY_OR_REFERRAL"
    ESCALATE = "ESCALATE"


@dataclass
class WorkflowTurnResult:
    """Output of a single conversation turn."""

    session_id: str
    state: WorkflowState
    reply: str
    language: str
    citations: List[Dict[str, Any]] = field(default_factory=list)
    escalated: bool = False


class NavigatorWorkflow:
    """Orchestrates state transitions, grounded retrieval, and audit logging."""

    MIN_RETRIEVAL_SCORE = 0.15

    def __init__(self, storage: Storage, retriever: HybridRetriever) -> None:
        self.storage = storage
        self.retriever = retriever

    def _transition(
        self,
        session_id: str,
        from_state: WorkflowState,
        to_state: WorkflowState,
        language: str,
        facts: Dict[str, Any],
    ) -> None:
        self.storage.upsert_session(session_id, to_state.value, language, facts)
        self.storage.log_audit(
            session_id,
            "STATE_TRANSITION",
            {"from": from_state.value, "to": to_state.value, "language": language},
        )

    def handle_turn(self, session_id: str, user_text: str) -> WorkflowTurnResult:
        """Process one user utterance through the FSM."""
        sess = self.storage.get_session(session_id)
        current_state = (
            WorkflowState(sess["state"]) if sess else WorkflowState.LISTEN
        )
        facts: Dict[str, Any] = sess["facts"] if sess else {}
        language = sess["language"] if sess else "en"

        if current_state == WorkflowState.ESCALATE:
            return WorkflowTurnResult(
                session_id=session_id,
                state=WorkflowState.ESCALATE,
                reply=(
                    "This session has been escalated to a human officer. "
                    "Please contact the official citizen helpline for further assistance."
                ),
                language=language,
                escalated=True,
            )

        # 1. UNDERSTAND
        self._transition(
            session_id, current_state, WorkflowState.UNDERSTAND, language, facts
        )
        hits: List[RetrievalHit] = self.retriever.search(user_text, top_k=3)
        self.storage.log_audit(
            session_id,
            "RETRIEVAL_HITS",
            {
                "query": user_text,
                "hits": [
                    {
                        "doc_name": h.chunk.doc_name,
                        "section_id": h.chunk.section_id,
                        "score": h.score,
                    }
                    for h in hits
                ],
            },
        )

        context_texts = [h.chunk.text for h in hits]
        intent: IntentExtraction = extract_intent(user_text, context_texts)
        language = intent.language_detected or language
        facts.update(intent.facts_collected)

        # 2. Authority boundary check
        if intent.requests_official_decision:
            self._transition(
                session_id, WorkflowState.UNDERSTAND, WorkflowState.ESCALATE, language, facts
            )
            self.storage.log_audit(
                session_id, "ESCALATION", {"reason": "official_decision_requested"}
            )
            return WorkflowTurnResult(
                session_id=session_id,
                state=WorkflowState.ESCALATE,
                reply=(
                    "I am a navigator and cannot make official eligibility or approval "
                    "decisions. Please consult the designated official authority."
                ),
                language=language,
                escalated=True,
            )

        # 3. Out-of-scope / hallucination trap check
        if intent.is_out_of_scope or not hits or hits[0].score < self.MIN_RETRIEVAL_SCORE:
            self._transition(
                session_id, WorkflowState.UNDERSTAND, WorkflowState.ESCALATE, language, facts
            )
            self.storage.log_audit(
                session_id, "ESCALATION", {"reason": "not_in_approved_pack"}
            )
            return WorkflowTurnResult(
                session_id=session_id,
                state=WorkflowState.ESCALATE,
                reply=(
                    "This information is not in the approved information pack. "
                    "I am escalating your request to a human support officer."
                ),
                language=language,
                escalated=True,
            )

        citations = [
            {
                "doc_name": h.chunk.doc_name,
                "section_id": h.chunk.section_id,
                "passage": h.chunk.text,
            }
            for h in hits
        ]

        # 4. Ambiguous eligibility check
        if intent.is_ambiguous:
            self._transition(
                session_id,
                WorkflowState.UNDERSTAND,
                WorkflowState.COLLECT_FACTS,
                language,
                facts,
            )
            return WorkflowTurnResult(
                session_id=session_id,
                state=WorkflowState.COLLECT_FACTS,
                reply=(
                    "The eligibility criterion is ambiguous based on the current details. "
                    "Could you clarify your exact situation, or I can refer you to the official authority."
                ),
                language=language,
                citations=citations,
            )

        # 5. Advance pathway -> checklist/summary
        next_state = (
            WorkflowState.COLLECT_FACTS
            if current_state == WorkflowState.LISTEN
            else WorkflowState.CHECKLIST
        )
        self._transition(
            session_id, WorkflowState.UNDERSTAND, next_state, language, facts
        )
        return WorkflowTurnResult(
            session_id=session_id,
            state=next_state,
            reply=(
                f"Based on {hits[0].chunk.doc_name} ({hits[0].chunk.section_id}): "
                f"{hits[0].chunk.text}"
            ),
            language=language,
            citations=citations,
        )
