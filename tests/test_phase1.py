"""Phase 1 unit tests: info-pack ingestion, PII masking, and SQLite storage."""

from pathlib import Path
from backend.ingestion import chunk_markdown_or_text, load_info_pack
from backend.pii import mask_pii
from backend.storage import Storage


def test_chunk_markdown_preserves_sections() -> None:
    md = "# Eligibility\nMust be 18+.\n\n## Documents\nAadhaar or Voter ID."
    chunks = chunk_markdown_or_text("guide.md", md)
    assert len(chunks) == 2
    assert chunks[0].doc_name == "guide.md"
    assert chunks[0].section_id == "Eligibility"
    assert "Must be 18+." in chunks[0].text
    assert chunks[1].section_id == "Documents"


def test_load_info_pack_missing_dir(tmp_path: Path) -> None:
    assert load_info_pack(tmp_path / "nonexistent") == []


def test_load_info_pack_reads_files(tmp_path: Path) -> None:
    (tmp_path / "service.md").write_text("# Step 1\nApply online.", encoding="utf-8")
    chunks = load_info_pack(tmp_path)
    assert len(chunks) == 1
    assert chunks[0].section_id == "Step 1"


def test_mask_pii_aadhaar_and_phone() -> None:
    raw = "My Aadhaar is 1234 5678 9012 and phone is +91 9876543210."
    masked = mask_pii(raw)
    assert "1234 5678" not in masked
    assert "XXXX-XXXX-9012" in masked
    assert "987654" not in masked
    assert "XXXXXX3210" in masked


def test_storage_session_and_audit_masks_pii(tmp_path: Path) -> None:
    db = Storage(tmp_path / "test.db")
    db.upsert_session("sess-1", "LISTEN", "hi", {"phone": "9876543210"})
    sess = db.get_session("sess-1")
    assert sess is not None
    assert sess["state"] == "LISTEN"
    assert sess["facts"]["phone"] == "XXXXXX3210"

    db.log_audit("sess-1", "USER_INPUT", {"text": "Aadhaar 1234-5678-9012"})
    logs = db.get_audit_trail("sess-1")
    assert len(logs) == 1
    assert logs[0]["payload"]["text"] == "Aadhaar XXXX-XXXX-9012"
