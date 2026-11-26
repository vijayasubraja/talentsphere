"""Automated verification suite for Phase 5: Professional Profile and Resume Management.

Validates:
- P5-T5: Profile SQLite persistence and round-trip retrieval.
- P5-T6: Profile completion scoring engine and section weight calculations.
- P5-T7: Resume document upload and ingestion UI in My Profile.
- P5-T8: Resume text extraction and parsing utility supporting PDF, DOCX, and TXT.
"""

from __future__ import annotations
import io
from pathlib import Path
import uuid
import pytest
from streamlit.testing.v1 import AppTest

import services.core
from services.core import (
    connect,
    register,
    login,
    get_profile,
    save_profile,
    extract_resume_text,
    parse_resume_data,
    calculate_profile_completion_details,
    profile_completion,
    list_skills,
)

APP_PATH = str(Path(__file__).parent.parent / "app.py")


def test_p5_t8_extract_resume_text_plain_text():
    """Verify extraction of plain text buffer and bytes."""
    sample_text = "John Doe\nSoftware Engineer\nPython, Docker, Kubernetes\nEmail: john@example.com"
    # From bytes
    extracted_from_bytes = extract_resume_text(sample_text.encode("utf-8"), "resume.txt")
    assert extracted_from_bytes == sample_text

    # From BytesIO
    buf = io.BytesIO(sample_text.encode("utf-8"))
    extracted_from_io = extract_resume_text(buf, "resume.txt")
    assert extracted_from_io == sample_text

    # Empty / none handling
    assert extract_resume_text(b"") == ""
    assert extract_resume_text(None) == ""


def test_p5_t8_extract_resume_text_docx():
    """Verify extraction of Word DOCX document."""
    from docx import Document
    doc = Document()
    doc.add_heading("Jane Smith", level=1)
    doc.add_paragraph("Experienced DevOps and Cloud Platform Architect.")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Skills"
    table.rows[0].cells[1].text = "Terraform, AWS, CI/CD"

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    extracted = extract_resume_text(buf, "jane_resume.docx")
    assert "Jane Smith" in extracted
    assert "Cloud Platform Architect" in extracted
    assert "Terraform" in extracted or "AWS" in extracted


def test_p5_t8_extract_resume_text_pdf():
    """Verify extraction of PDF document using ReportLab generated sample."""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.drawString(100, 750, "Marcus Vance - Senior Solutions Architect")
    c.drawString(100, 730, "Specialized in Kubernetes, System Design, and Microservices.")
    c.drawString(100, 710, "Email: marcus.vance@talentsphere.io")
    c.showPage()
    c.save()
    buf.seek(0)

    extracted = extract_resume_text(buf, "marcus_resume.pdf")
    assert "Marcus Vance" in extracted
    assert "Kubernetes" in extracted
    assert "marcus.vance@talentsphere.io" in extracted


def test_p5_t8_parse_resume_data():
    """Verify parsing of extracted text into contact info, skills, and metrics."""
    raw_text = """
    Alexandra Chen
    Principal Cloud Engineer | Seattle, WA
    Email: alexandra.chen@techsphere.dev
    Phone: +1 (206) 555-0199
    LinkedIn: linkedin.com/in/alexandrachen
    GitHub: github.com/alexandrachen

    Summary:
    Over 8 years of engineering scalable microservices with Python, FastAPI, and Kubernetes.
    Led cross-functional teams in zero-downtime AWS migrations.

    Experience:
    Staff DevOps Architect at Nexus Cloud (2021 - Present)
    • Architected multi-region Terraform pipelines with automated CI/CD.
    • Improved deployment velocity by 45% using Docker containers.

    Education:
    BS Computer Science, University of Washington
    """

    parsed = parse_resume_data(raw_text)
    assert parsed["email"] == "alexandra.chen@techsphere.dev"
    assert "206" in parsed["phone"]
    assert any("linkedin.com/in/alexandrachen" in u for u in parsed["urls"])
    assert any("github.com/alexandrachen" in u for u in parsed["urls"])
    assert "Python" in parsed["matched_skills"]
    assert "Kubernetes" in parsed["matched_skills"]
    assert "AWS" in parsed["matched_skills"]
    assert "Docker" in parsed["matched_skills"]
    assert parsed["word_count"] > 40
    assert parsed["reading_time_minutes"] >= 1
    assert "Summary" in parsed["sections"]
    assert "Experience" in parsed["sections"]
    assert "Education" in parsed["sections"]


def test_p5_t5_profile_sqlite_persistence_roundtrip():
    """Verify P5-T5: Complete SQLite profile persistence round-trip."""
    email = f"p5-user-{uuid.uuid4().hex[:8]}@talentsphere.io"
    ok, _ = register("Phase 5 Test User", email, "SecurePass123!")
    assert ok
    user = login(email, "SecurePass123!")
    uid = user["id"]

    # Initial profile state
    prof_before = get_profile(uid)
    assert prof_before is not None
    assert prof_before["email"] == email

    # Full profile update
    profile_payload = {
        "job_title": "Staff Platform Architect",
        "department": "Infrastructure Engineering",
        "location": "San Francisco, CA",
        "phone": "+1 415-555-0144",
        "summary": "Platform architect with expertise in large-scale multi-tenant infrastructure.",
        "linkedin": "https://linkedin.com/in/p5testuser",
        "portfolio": "https://github.com/p5testuser",
        "target_role": "Technical Lead",
        "career_goal": "Direct organization-wide cloud platform strategy.",
        "resume_text": "Sample ingested resume text for staff architect.",
    }
    save_profile(uid, profile_payload)

    # Verify retrieval
    prof_after = get_profile(uid)
    assert prof_after["job_title"] == "Staff Platform Architect"
    assert prof_after["department"] == "Infrastructure Engineering"
    assert prof_after["location"] == "San Francisco, CA"
    assert prof_after["phone"] == "+1 415-555-0144"
    assert prof_after["summary"] == "Platform architect with expertise in large-scale multi-tenant infrastructure."
    assert prof_after["linkedin"] == "https://linkedin.com/in/p5testuser"
    assert prof_after["portfolio"] == "https://github.com/p5testuser"
    assert prof_after["target_role"] == "Technical Lead"
    assert prof_after["career_goal"] == "Direct organization-wide cloud platform strategy."
    assert prof_after["resume_text"] == "Sample ingested resume text for staff architect."
    assert prof_after["updated_at"] is not None


def test_p5_t6_profile_completion_scoring_engine():
    """Verify P5-T6: Profile completion scoring engine and section weight formulas."""
    user = {"name": "Morgan Davis", "email": "morgan@example.com"}
    profile = {
        "phone": "+1 555-0188",
        "location": "Boston, MA",
        "job_title": "Site Reliability Engineer",
        "summary": "Dedicated SRE specializing in high-availability distributed systems.",
    }
    skills = [{"name": "Linux", "category": "Technical", "proficiency": "Advanced"}]

    details_partial = calculate_profile_completion_details(profile, skills, user)
    # Personal Info (15%) + Summary (15%) + Skills (8%) = 38%
    assert details_partial["percentage"] == 38
    assert "Personal Information" in details_partial["completed_sections"]
    assert "Professional Summary" in details_partial["completed_sections"]
    assert "Education" in details_partial["incomplete_sections"]

    # Add education, experience, and projects
    profile["company"] = "Global Tech"
    profile["linkedin"] = "https://linkedin.com/in/morgandavis"
    profile["education"] = [{"degree": "BS EE", "institution": "Northeastern"}]
    profile["experience"] = [{"role": "Senior SRE", "company": "Global Tech"}]
    profile["projects"] = [{"title": "Chaos Engineering Harness"}]
    profile["certifications"] = [{"name": "CKA", "issuer": "CNCF"}]
    profile["target_role"] = "Principal SRE"
    profile["career_goal"] = "Lead enterprise reliability architecture."

    details_full = calculate_profile_completion_details(profile, skills, user)
    assert details_full["percentage"] == 100
    assert len(details_full["incomplete_sections"]) == 0

    # Rule-based 11-dimension check
    pct_11, missing_11 = profile_completion(profile, skills)
    assert "Resume content" in missing_11

    # Ingest resume
    profile["resume_text"] = "Morgan Davis resume content with SRE experience..."
    pct_11_after, missing_11_after = profile_completion(profile, skills)
    assert "Resume content" not in missing_11_after
    assert pct_11_after == 100


def test_p5_t7_profile_view_ui_rendering_and_resume_uploader():
    """Verify P5-T7: Profile page renders Section F with resume uploader."""
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = 1
    at.session_state["current_page"] = "My Profile"
    at.run()
    assert not at.exception

    # Section F Resume Uploader widget exists
    uploader = at.file_uploader(key="profile_resume_uploader")
    assert uploader is not None
    assert uploader.label == "Select Resume File"


def test_p5_t4_t5_edit_mode_contact_and_career_targets():
    """Verify Edit mode allows updating professional contact details and links."""
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = 1
    at.session_state["current_page"] = "My Profile"
    at.run()
    assert not at.exception

    # Enter edit mode
    btn_edit = at.button(key="btn_enter_edit_mode")
    assert btn_edit is not None
    btn_edit.click()
    at.run()
    assert not at.exception
    assert at.session_state["is_editing_profile"] is True

    # Check that contact inputs are available
    assert at.text_input(key="draft_phone_in") is not None
    assert at.text_input(key="draft_linkedin_in") is not None
    assert at.text_input(key="draft_portfolio_in") is not None
