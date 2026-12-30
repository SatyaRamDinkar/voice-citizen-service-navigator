# Development Log

## Phase 1: Project Setup & Info-Pack Ingestion (Completed)
- Initialized project skeleton (`backend/`, `tests/`, `requirements.txt`, `.env.example`, `Makefile`, `.gitignore`).
- Implemented section-aware info-pack chunker in `backend/ingestion.py` preserving `doc_name`, `section_id`, and exact passage text.
- Implemented PII masking (`backend/pii.py`) for Aadhaar and Indian phone numbers.
- Implemented SQLite persistence (`backend/storage.py`) for sessions, audit trail, and case files.
- Added FastAPI `/health` endpoint (`backend/main.py`).
- Ran `python -m pytest tests/test_phase1.py -v`: **5/5 tests passed**.

## Phase 2: Speech Input (Pluggable ASR) (Completed)
- Implemented `ASRProvider` interface, `MockASRProvider` (text/bytes fallback), and `SarvamASRProvider` (`hi-IN`, `te-IN`, `en-IN`, code-mixed) in `backend/asr.py`.
- Added synthetic WAV noise injection (`add_synthetic_noise_wav`) and Word Error Rate (`compute_wer`) utilities in `backend/audio_utils.py`.
- Ran `python -m pytest -v`: **10/10 tests passed**.

## Phase 3: Language Understanding & Hybrid Retrieval (Completed)
- Implemented `HybridRetriever` (`rank_bm25` + character-ngram cosine similarity) in `backend/retrieval.py`.
- Implemented Pydantic-validated `IntentExtraction` and `extract_intent()` in `backend/nlu.py` with Gemini API integration and deterministic offline fallback.
- Ran `python -m pytest -v`: **12/12 tests passed**.

## Phase 4: State Machine & Workflow Orchestration (Completed)
- Implemented explicit FSM (`WorkflowState`, `NavigatorWorkflow`) in `backend/workflow.py` with SQLite session persistence and audit-trail logging.
- Added authority-boundary refusal, out-of-pack escalation, and ambiguous-criterion handling.
- Ran `python -m pytest -v`: **15/15 tests passed**.

## Phase 5: Checklist, Case File & Mock Summary (Completed)
- Implemented `check_missing_documents()`, `build_case_file()`, `ServiceReadinessCaseFile`, and `export_case_file_pdf()` in `backend/casefile.py`.
- Verified PII masking in case file facts, alternative-document matching, and PDF generation.
- Ran `python -m pytest -v`: **17/17 tests passed**.

## Phase 6: Frontend UI & FastAPI Integration (Completed)
- Wired `/chat`, `/audio`, `/session/{session_id}`, and `/casefile/{session_id}/pdf` in `backend/main.py`.
- Built Streamlit UI (`frontend/app.py`) with `st.audio_input` mic recording, text fallback, FSM stage indicator, expandable source citations, and PDF download link.
- Ran `python -m pytest -v`: **20/20 tests passed**.

## Phase 7: Test Harness, Baseline & Evaluation (Completed)
- Created 25-utterance golden scenario set in `tests/scenarios/golden_scenarios.json` and sample info pack `data/info_pack/dl_renewal.md`.
- Implemented `tests/eval.py` computing task completion, citation accuracy, refusal correctness, median/p95 latency, cost/journey, and no-retrieval baseline comparison.
- Ran `python -m pytest -v` and `python tests/eval.py`.

## Phase 8: Documentation & 5-Minute Demo (Completed)
- Finalized `README.md` with architecture, FSM diagram, evaluation metrics, cost/latency, and honest failure disclosure.
- Created `DEMO_SCRIPT.md` for the 5-minute recorded walkthrough.
- Ran final `python -m pytest -v`: **22/22 tests passed**.
