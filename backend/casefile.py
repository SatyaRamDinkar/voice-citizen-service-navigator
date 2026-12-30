"""Missing-document checker, Service-Readiness Case File, and PDF export."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
import uuid
from pydantic import BaseModel, Field
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from backend.pii import mask_pii


class DocumentRequirement(BaseModel):
    """A required document with optional pack-approved alternatives and citation."""

    name: str
    alternatives: List[str] = Field(default_factory=list)
    citation: str = ""


class MissingDocumentItem(BaseModel):
    """Represents a missing document and its approved alternatives."""

    document: str
    alternatives: List[str] = Field(default_factory=list)
    citation: str = ""


class ServiceReadinessCaseFile(BaseModel):
    """Structured output of the Citizen Service Navigator."""

    case_id: str = Field(default_factory=lambda: f"CASE-{uuid.uuid4().hex[:8].upper()}")
    session_id: str
    audit_id: str
    pathway: str
    facts_collected: Dict[str, Any] = Field(default_factory=dict)
    present_documents: List[str] = Field(default_factory=list)
    missing_documents: List[MissingDocumentItem] = Field(default_factory=list)
    checklist: List[str] = Field(default_factory=list)
    recommended_next_action: str
    mock_application_summary: str
    citations: List[Dict[str, str]] = Field(default_factory=list)
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


def check_missing_documents(
    requirements: List[DocumentRequirement],
    provided_docs: List[str],
) -> Tuple[List[str], List[MissingDocumentItem]]:
    """Compare provided documents against requirements and surface alternatives."""
    provided_norm = {d.strip().lower() for d in provided_docs}
    present: List[str] = []
    missing: List[MissingDocumentItem] = []

    for req in requirements:
        req_norm = req.name.strip().lower()
        alt_norms = [a.strip().lower() for a in req.alternatives]
        if req_norm in provided_norm or any(a in provided_norm for a in alt_norms):
            present.append(req.name)
        else:
            missing.append(
                MissingDocumentItem(
                    document=req.name,
                    alternatives=req.alternatives,
                    citation=req.citation,
                )
            )
    return present, missing


def build_case_file(
    session_id: str,
    pathway: str,
    facts: Dict[str, Any],
    requirements: List[DocumentRequirement],
    provided_docs: List[str],
    citations: List[Dict[str, str]],
) -> ServiceReadinessCaseFile:
    """Construct a PII-masked Service-Readiness Case File with mock summary."""
    present, missing = check_missing_documents(requirements, provided_docs)
    masked_facts = {k: mask_pii(str(v)) for k, v in facts.items()}

    checklist = [f"[READY] {doc}" for doc in present] + [
        f"[MISSING] {m.document}"
        + (f" (Alternatives: {', '.join(m.alternatives)})" if m.alternatives else "")
        for m in missing
    ]

    if missing:
        next_action = (
            "Gather the missing documents listed above (or their approved alternatives) "
            "before visiting the citizen service centre."
        )
    else:
        next_action = (
            "All required documents are ready. Proceed to submit your application "
            "at the designated portal or citizen service centre."
        )

    mock_summary = (
        f"MOCK APPLICATION SUMMARY (NOT AN OFFICIAL SUBMISSION)\n"
        f"Pathway: {pathway}\n"
        f"Readiness: {len(present)}/{len(requirements)} documents ready.\n"
        f"Note: This assistant is a navigator only and does not make official eligibility decisions."
    )

    return ServiceReadinessCaseFile(
        session_id=session_id,
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        pathway=pathway,
        facts_collected=masked_facts,
        present_documents=present,
        missing_documents=missing,
        checklist=checklist,
        recommended_next_action=next_action,
        mock_application_summary=mock_summary,
        citations=citations,
    )


def export_case_file_pdf(case_file: ServiceReadinessCaseFile, output_path: Path) -> Path:
    """Export the Service-Readiness Case File to a clean PDF."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=A4)
    width, height = A4
    y = height - 50

    def draw_line(text: str, bold: bool = False) -> None:
        nonlocal y
        if y < 60:
            c.showPage()
            y = height - 50
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 10)
        c.drawString(45, y, text[:95])
        y -= 16

    draw_line("SERVICE-READINESS CASE FILE (MOCK / NAVIGATOR OUTPUT)", bold=True)
    draw_line(f"Case ID: {case_file.case_id} | Audit ID: {case_file.audit_id}")
    draw_line(f"Pathway: {case_file.pathway}")
    y -= 8

    draw_line("Checklist:", bold=True)
    for item in case_file.checklist:
        draw_line(f"  - {item}")
    y -= 8

    draw_line("Recommended Next Action:", bold=True)
    draw_line(f"  {case_file.recommended_next_action}")
    y -= 8

    draw_line("Mock Application Summary:", bold=True)
    for line in case_file.mock_application_summary.splitlines():
        draw_line(f"  {line}")

    c.save()
    return output_path
