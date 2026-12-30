# Voice-First Citizen Service Navigator
**EY Techathon 7.0 — Problem Statement 1: "AI for Every Citizen"**

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B)
![Tests](https://img.shields.io/badge/Tests-24%2F24%20Passing-brightgreen)

A voice-first, multilingual AI assistant that guides citizens from an unstructured spoken need (English, Hindi, Telugu, or code-mixed speech) to a structured **Service-Readiness Case File** (JSON + PDF) grounded strictly in the organiser-approved information pack (`/data/info_pack/`).

> **Strict Authority Boundary:** This assistant acts solely as a **navigator and facilitator**. It never claims to make official eligibility or approval decisions, never invents facts outside `/data/info_pack/`, and never connects to live government systems.

---

## Key Capabilities
- **Multilingual & Code-Mixed Voice Input:** Pluggable `ASRProvider` interface supporting `SarvamASRProvider` (`hi-IN`, `te-IN`, `en-IN`, code-mixed) and `MockASRProvider` fallback, plus domain-adapted post-ASR normalization (`backend/asr_postprocess.py`).
- **Grounded Hybrid Retrieval:** Combines `BM25Okapi` lexical search with semantic scoring (`backend/retrieval.py`) over section-aware info-pack chunks (`backend/ingestion.py`), surfacing exact `doc_name`, `section_id`, and supporting passages.
- **Structured NLU & Guardrails:** Pydantic-validated `IntentExtraction` (`backend/nlu.py`) with authority-boundary detection (`requests_official_decision`), ambiguity handling, and out-of-pack escalation.
- **Explicit Finite State Machine (FSM):** Persisted in SQLite (`backend/storage.py`) with full audit-trail logging and automatic Aadhaar/phone PII masking (`backend/pii.py`).
- **Service-Readiness Case File & PDF Export:** Missing-document checker with pack-approved alternatives, personalised checklist, mock application summary, and `reportlab` PDF export (`backend/casefile.py`).

---

## Architecture & State Machine

```text
LISTEN -> UNDERSTAND -> IDENTIFY_PATHWAY -> COLLECT_FACTS -> CHECK_MISSING -> CHECKLIST -> SUMMARY_OR_REFERRAL
                 \-> ESCALATE (terminal: official decision requested / out-of-pack / unsupported)
```

| Module | Responsibility |
| :--- | :--- |
| `backend/ingestion.py` | Deterministic, section-aware chunking of `/data/info_pack/` |
| `backend/asr.py` & `asr_postprocess.py` | Pluggable ASR (`Sarvam` / `Mock`) + domain-term normalization |
| `backend/audio_utils.py` | Synthetic noise injection, speed perturbation, WER, and RTF (`compute_rtf`) |
| `backend/retrieval.py` | Hybrid BM25 + semantic search with citation metadata |
| `backend/nlu.py` | Gemini API structured intent/fact extraction + offline fallback |
| `backend/workflow.py` | Explicit FSM orchestration, guardrails, and audit logging |
| `backend/casefile.py` | Missing-doc checker, Case File builder, and PDF exporter |
| `backend/pii.py` & `storage.py` | Aadhaar/phone PII masking and SQLite persistence |
| `backend/main.py` | FastAPI server (`/health`, `/chat`, `/audio`, `/session/{id}`, `/casefile/{id}/pdf`) |
| `frontend/app.py` | Streamlit UI with mic input, FSM stage, citations, and PDF download |

---

## Quickstart

```bash
# 1. Configure environment
cp .env.example .env
# Add GEMINI_API_KEY and SARVAM_API_KEY (optional for offline/mock mode)

# 2. Install dependencies & run tests
make install
make test

# 3. Start FastAPI backend (http://localhost:8000)
make run

# 4. In a second terminal, start Streamlit UI (http://localhost:8501)
streamlit run frontend/app.py
```

---

## Evaluation & Baseline Comparison (`python -m tests.eval`)
Evaluated on **25 golden scenarios** (`tests/scenarios/golden_scenarios.json`) covering clean EN/HI/TE, code-mixed speech, noisy ASR, mid-chat language switching, ambiguous eligibility, missing documents, official-decision attempts, out-of-scope requests, and hallucination traps (offline fallback mode):

| Metric | NavigatorWorkflow | No-Retrieval Baseline |
| :--- | :---: | :---: |
| **Task Completion Rate** | `56.0%` | `68.0%` *(never refuses)* |
| **Citation Accuracy** | `58.82%` | `0.0%` *(ungrounded)* |
| **Refusal Correctness** | `50.0%` *(100% on explicit decision requests)* | `0.0%` |
| **Median / p95 Latency** | `88.9 ms` / `112.28 ms` | — |
| **Est. Cost per Journey** | `~$0.0012` | — |

### Known Limitations & Failed Cases
1. **Cross-Script Offline Retrieval:** Without `GEMINI_API_KEY`, pure Devanagari (`S04`, `S05`, `S13`) and Telugu (`S06`, `S07`) queries have low lexical overlap with English info-pack chunks, causing false escalations.
2. **Overlapping-Keyword Hallucination Traps:** Without an LLM classifier, out-of-scope queries containing domain keywords like *"driving"* or *"RTO"* (`S21`, `S23`, `S24`, `S25`) can pass the retrieval threshold. Enabling `GEMINI_API_KEY` resolves both limitations.

---

## Comparison with Base IEEE Papers & Limitations Addressed
| Base Paper | Paper's Limitation | How Our Project Addresses It |
| :--- | :--- | :--- |
| **Vaddepalli & Neelakandan (2026)** | Monolingual Telugu only (strips Roman/mixed script); no noise/streaming evaluation; ASR-only. | Supports code-mixed EN/HI/TE via pluggable ASR (`backend/asr.py`), synthetic noise + speed perturbation (`backend/audio_utils.py`), and end-to-end grounded RAG + FSM. |
| **Palivela et al. (2025)** | Heavy 10,800-hr compute requirement; LID error propagation; no downstream NLU/safety. | Lightweight pluggable ASR + post-ASR domain normalization (`backend/asr_postprocess.py`), Pydantic NLU (`backend/nlu.py`), and explicit FSM with refusal/escalation (`backend/workflow.py`). |
| **Singh et al. (2025)** | High baseline WER (26.51%); no noisy/RTF benchmarking; no grounding or PII protection. | Post-ASR domain term correction, RTF benchmarking (`compute_rtf`), source-cited RAG (`backend/retrieval.py`), and automatic Aadhaar/phone PII masking (`backend/pii.py`). |

---

## Additional Documentation
- [DEVLOG.md](DEVLOG.md) — Phase-by-phase build & test log
- [DEMO_SCRIPT.md](DEMO_SCRIPT.md) — 5-minute recorded walkthrough script
