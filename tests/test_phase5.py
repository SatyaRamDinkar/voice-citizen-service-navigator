"""Phase 5 unit tests: missing-document checker, case file, PII masking, and PDF export."""

from pathlib import Path

from backend.casefile import (
    DocumentRequirement,
    build_case_file,
    check_missing_documents,
    export_case_file_pdf,
)


def test_check_missing_documents_with_alternatives() -> None:
    reqs = [
        DocumentRequirement(name="Aadhaar Card", alternatives=["Voter ID"], citation="doc.md#Docs"),
        DocumentRequirement(name="Form 1A", alternatives=[], citation="doc.md#Medical"),
    ]
    present, missing = check_missing_documents(reqs, ["Voter ID"])
    assert present == ["Aadhaar Card"]
    assert len(missing) == 1
    assert missing[0].document == "Form 1A"


def test_build_case_file_and_export_pdf(tmp_path: Path) -> None:
    reqs = [
        DocumentRequirement(name="Aadhaar Card", alternatives=["Passport"], citation="doc.md#ID"),
        DocumentRequirement(name="Address Proof", alternatives=["Electricity Bill"], citation="doc.md#Addr"),
    ]
    cf = build_case_file(
        session_id="sess-5",
        pathway="Driving Licence Renewal",
        facts={"phone": "9876543210", "age": "35"},
        requirements=reqs,
        provided_docs=["Aadhaar Card"],
        citations=[{"doc_name": "doc.md", "section_id": "ID", "passage": "Aadhaar or Passport."}],
    )
    assert cf.facts_collected["phone"] == "XXXXXX3210"
    assert cf.present_documents == ["Aadhaar Card"]
    assert len(cf.missing_documents) == 1
    assert "MOCK APPLICATION SUMMARY" in cf.mock_application_summary

    pdf_path = export_case_file_pdf(cf, tmp_path / "case_file.pdf")
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 0
