"""FastAPI entrypoint for the Voice-First Citizen Service Navigator."""

from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.asr import get_asr_provider
from backend.asr_postprocess import normalize_asr_transcript
from backend.casefile import DocumentRequirement, build_case_file, export_case_file_pdf
from backend.config import settings
from backend.ingestion import load_info_pack
from backend.retrieval import HybridRetriever
from backend.storage import Storage
from backend.workflow import NavigatorWorkflow

app = FastAPI(
    title="Voice-First Citizen Service Navigator",
    version="0.2.0",
)


class ChatRequest(BaseModel):
    session_id: str
    text: str


def _get_workflow() -> NavigatorWorkflow:
    storage = Storage(settings.sqlite_db_path)
    chunks = load_info_pack(settings.info_pack_dir)
    retriever = HybridRetriever(chunks)
    return NavigatorWorkflow(storage=storage, retriever=retriever)


@app.get("/health")
def health_check() -> dict:
    """Basic health check reporting loaded info-pack chunk count."""
    chunks = load_info_pack(settings.info_pack_dir)
    return {
        "status": "ok",
        "info_pack_chunks": len(chunks),
        "asr_provider": settings.asr_provider,
    }


@app.post("/chat")
def chat_turn(req: ChatRequest) -> Dict[str, Any]:
    """Process a text turn through the FSM."""
    wf = _get_workflow()
    res = wf.handle_turn(req.session_id, req.text)
    return {
        "session_id": res.session_id,
        "state": res.state.value,
        "reply": res.reply,
        "language": res.language,
        "citations": res.citations,
        "escalated": res.escalated,
    }


@app.post("/audio")
async def audio_turn(
    session_id: str = Form(...),
    language_hint: str = Form("en-IN"),
    file: UploadFile = File(...),
) -> Dict[str, Any]:
    """Transcribe uploaded audio via pluggable ASR and process through the FSM."""
    audio_bytes = await file.read()
    asr = get_asr_provider()
    transcript = asr.transcribe(audio_bytes, language_hint=language_hint)
    if transcript.error:
        raise HTTPException(status_code=502, detail=transcript.error)

    wf = _get_workflow()
    cleaned_transcript = normalize_asr_transcript(transcript.text)
    res = wf.handle_turn(session_id, cleaned_transcript)
    return {
        "session_id": res.session_id,
        "transcript": cleaned_transcript,
        "asr_provider": transcript.provider,
        "asr_latency_ms": transcript.latency_ms,
        "state": res.state.value,
        "reply": res.reply,
        "language": res.language,
        "citations": res.citations,
        "escalated": res.escalated,
    }


@app.get("/session/{session_id}")
def get_session(session_id: str) -> Dict[str, Any]:
    """Retrieve session state and audit trail."""
    storage = Storage(settings.sqlite_db_path)
    sess = storage.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session": sess,
        "audit_trail": storage.get_audit_trail(session_id),
    }


@app.get("/casefile/{session_id}/pdf")
def download_case_file_pdf(session_id: str) -> FileResponse:
    """Generate and return a PDF Service-Readiness Case File for the session."""
    storage = Storage(settings.sqlite_db_path)
    sess = storage.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")

    cf = build_case_file(
        session_id=session_id,
        pathway="Citizen Service Navigation",
        facts=sess.get("facts", {}),
        requirements=[
            DocumentRequirement(
                name="Identity Proof (Aadhaar)",
                alternatives=["Voter ID", "Passport"],
                citation="info_pack",
            )
        ],
        provided_docs=[],
        citations=[],
    )
    out_path = Path("data/case_files") / f"{session_id}.pdf"
    export_case_file_pdf(cf, out_path)
    return FileResponse(
        path=str(out_path),
        media_type="application/pdf",
        filename=f"case_file_{session_id}.pdf",
    )
