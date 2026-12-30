"""Phase 3 unit tests: hybrid retrieval and Pydantic-validated NLU extraction."""

from backend.ingestion import InfoChunk
from backend.nlu import IntentExtraction, extract_intent
from backend.retrieval import HybridRetriever


def test_hybrid_retriever_ranks_relevant_chunk_first() -> None:
    chunks = [
        InfoChunk("doc::1", "guide.md", "Fees", "Application fee is Rs. 200."),
        InfoChunk(
            "doc::2",
            "guide.md",
            "Documents",
            "Required documents: Aadhaar Card, Address Proof, and Passport Photo.",
        ),
        InfoChunk("doc::3", "guide.md", "Timeline", "Processing takes 15 working days."),
    ]
    retriever = HybridRetriever(chunks)
    hits = retriever.search("what documents are required?", top_k=2)
    assert len(hits) == 2
    assert hits[0].chunk.section_id == "Documents"
    assert hits[0].score >= hits[1].score


def test_extract_intent_fallback_language_and_decision_flag() -> None:
    res_en = extract_intent("Please approve my application right now")
    assert isinstance(res_en, IntentExtraction)
    assert res_en.language_detected == "en"
    assert res_en.requests_official_decision is True

    res_mixed = extract_intent("मेरा driving licence renew करना है")
    assert res_mixed.language_detected == "mixed"
    assert res_mixed.requests_official_decision is False
