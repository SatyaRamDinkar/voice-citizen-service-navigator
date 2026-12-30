# Voice-First Citizen Service Navigator
*(EY Techathon 7.0 — Problem Statement 1: "AI for Every Citizen")*

## Overview
A voice-first assistant that guides citizens from an unstructured spoken need (English, Hindi, Telugu, or code-mixed speech) to a structured **Service-Readiness Case File** (JSON + PDF) grounded strictly in the organiser-approved information pack (`/data/info_pack/`).

> **Authority Boundary:** This assistant is a **navigator and facilitator only**. It never claims to make official eligibility or approval decisions and never connects to live government systems.

## Quickstart
```bash
cp .env.example .env
make install
make test
make run
```
In a second terminal, launch the Streamlit UI:
```bash
streamlit run frontend/app.py
```

## Architecture
- **Speech Input (`backend/asr.py`):** Pluggable `ASRProvider` interface (`SarvamASRProvider` for `hi-IN`/`te-IN`/`en-IN` + `MockASRProvider` fallback).
- **Language Understanding (`backend/nlu.py`):** Gemini API structured extraction into Pydantic `IntentExtraction` (with offline rule-based fallback).
- **Hybrid Retrieval (`backend/retrieval.py`):** `BM25Okapi` + character-ngram cosine similarity over section-aware info-pack chunks (`backend/ingestion.py`).
- **Workflow Orchestration (`backend/workflow.py`):** Explicit FSM persisted in SQLite (`backend/storage.py`) with PII masking (`backend/pii.py`).
- **Case File & PDF (`backend/casefile.py`):** Missing-document checker with approved alternatives, mock application summary, and `reportlab` PDF export.

### State Machine
```
LISTEN -> UNDERSTAND -> IDENTIFY_PATHWAY -> COLLECT_FACTS -> CHECK_MISSING -> CHECKLIST -> SUMMARY_OR_REFERRAL
                 \-> ESCALATE (terminal: official decision requested / out-of-pack / unsupported)
```

## Evaluation & Baseline Comparison (`python -m tests.eval`)
Evaluated on 25 golden scenarios (`tests/scenarios/golden_scenarios.json`) in offline fallback mode:
- **Task Completion Rate:** `56.0%` (vs. `68.0%` no-retrieval baseline, which never refuses out-of-scope queries)
- **Citation Accuracy:** `58.82%`
- **Refusal Correctness:** `50.0%` (100% on explicit official-decision requests)
- **Latency:** Median `88.9 ms` | p95 `112.28 ms`
- **Estimated Cost per Journey:** `~$0.0012` (Gemini Flash tokens + Sarvam ASR per minute)

## Known Limitations & Failed Cases
1. **Cross-Script Offline Retrieval:** Without `GEMINI_API_KEY`, pure Devanagari (`S04`, `S05`, `S13`) and Telugu (`S06`, `S07`) queries have low lexical overlap with English info-pack chunks, causing false escalations.
2. **Overlapping-Keyword Hallucination Traps:** Without an LLM classifier, out-of-scope queries containing domain keywords like "driving" or "RTO" (`S21`, `S23`, `S24`, `S25`) can pass the retrieval threshold. Enabling `GEMINI_API_KEY` resolves both limitations.

## Comparison with Base IEEE Papers & Limitations Addressed
| Base Paper | Paper's Limitation | How Our Project Addresses It |
| :--- | :--- | :--- |
| **Vaddepalli & Neelakandan (2026)** | Monolingual Telugu only (strips Roman/mixed script); no noise/streaming evaluation; ASR-only. | Supports code-mixed EN/HI/TE via pluggable ASR (`backend/asr.py`), synthetic noise + speed perturbation (`backend/audio_utils.py`), and end-to-end grounded RAG + FSM. |
| **Palivela et al. (2025)** | Heavy 10,800-hr compute requirement; LID error propagation; no downstream NLU/safety. | Lightweight pluggable ASR + post-ASR domain normalization (`backend/asr_postprocess.py`), Pydantic NLU (`backend/nlu.py`), and explicit FSM with refusal/escalation (`backend/workflow.py`). |
| **Singh et al. (2025)** | High baseline WER (26.51%); no noisy/RTF benchmarking; no grounding or PII protection. | Post-ASR domain term correction, RTF benchmarking (`compute_rtf`), source-cited RAG (`backend/retrieval.py`), and automatic Aadhaar/phone PII masking (`backend/pii.py`). |
