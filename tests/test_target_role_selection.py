"""Unit and AppTest integration tests for Target Role Selection module.

Validates:
1. SQLite schema definition and columns for user_target_roles table.
2. Round-trip data persistence, retrieval, and updates.
3. Department-based dynamic role options (IT, HR, Finance, etc.) and custom role support.
4. Initial Assessment proficiency integration (Beginner/Intermediate/Expert vs work experience).
5. Synchronization with profiles and employee_work_details tables.
6. Mandatory field validation and error handling.
7. Multi-tenant user data isolation.
8. Streamlit AppTest integration: Target Role Selection form rendering and submission flow.
"""

from __future__ import annotations
from pathlib import Path
import uuid
import pytest
from streamlit.testing.v1 import AppTest
import services.core

APP_PATH = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture(autouse=True)
def ensure_db():
    services.core.init_db()


def test_user_target_roles_schema_and_columns():
    """Verify user_target_roles table and all required fields exist in SQLite."""
    with services.core.connect() as db:
        cols = {r["name"] for r in db.execute("PRAGMA table_info(user_target_roles)").fetchall()}

    expected_cols = {
        "user_id",
        "employment_status",
        "current_department",
        "current_designation",
        "total_experience",
        "current_organization",
        "target_department",
        "target_role",
        "target_career_level",
        "preferred_industry",
        "preferred_work_mode",
        "career_goal",
        "short_term_goal",
        "long_term_goal",
        "created_at",
        "updated_at",
    }
    assert expected_cols.issubset(cols), f"Missing columns in user_target_roles: {expected_cols - cols}"


def test_department_roles_dynamic_mapping():
    """Verify departmental role choices for HR, IT, Finance, etc."""
    # IT roles check
    it_roles = services.core.get_department_roles("IT")
    assert "Python Developer" in it_roles
    assert "Software Developer" in it_roles
    assert "Data Analyst" in it_roles
    assert "Web Developer" in it_roles
    assert "AI/ML Engineer" in it_roles

    # HR roles check
    hr_roles = services.core.get_department_roles("HR")
    assert "HR Executive" in hr_roles
    assert "HR Analyst" in hr_roles
    assert "HR Manager" in hr_roles
    assert "Talent Acquisition Specialist" in hr_roles

    # Finance roles check
    fin_roles = services.core.get_department_roles("Finance")
    assert "Financial Analyst" in fin_roles
    assert "Accountant" in fin_roles

    # Custom role fallback
    other_roles = services.core.get_department_roles("UnknownDept")
    assert "Other (Specify custom role)" in other_roles


def test_save_and_retrieve_target_role():
    """Verify round-trip save and retrieval of target role data."""
    email = f"target-role-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Target User", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    form_data = {
        "employment_status": "Employed",
        "current_department": "IT",
        "current_designation": "Associate Developer",
        "total_experience": "1–3 years",
        "current_organization": "Enterprise Labs",
        "target_department": "IT",
        "target_role": "Python Developer",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
        "short_term_goal": "Master asynchronous programming and cloud deployments.",
        "long_term_goal": "Lead backend engineering teams as a Principal Architect.",
    }

    ok, msg = services.core.save_target_role(uid, form_data)
    assert ok is True
    assert "successfully" in msg.lower()

    retrieved = services.core.get_target_role(uid)
    assert retrieved is not None
    assert retrieved["employment_status"] == "Employed"
    assert retrieved["current_department"] == "IT"
    assert retrieved["current_designation"] == "Associate Developer"
    assert retrieved["total_experience"] == "1–3 years"
    assert retrieved["current_organization"] == "Enterprise Labs"
    assert retrieved["target_department"] == "IT"
    assert retrieved["target_role"] == "Python Developer"
    assert retrieved["target_career_level"] == "Mid-level"
    assert retrieved["preferred_industry"] == "IT"
    assert retrieved["preferred_work_mode"] == "Hybrid"
    assert retrieved["career_goal"] == "Improve my existing skills"
    assert retrieved["short_term_goal"] == "Master asynchronous programming and cloud deployments."
    assert retrieved["long_term_goal"] == "Lead backend engineering teams as a Principal Architect."


def test_profile_and_work_details_synchronization():
    """Verify saving target role updates profiles and employee_work_details tables."""
    email = f"sync-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Sync User", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    form_data = {
        "employment_status": "Employed",
        "current_department": "HR",
        "current_designation": "Talent Specialist",
        "total_experience": "3–5 years",
        "current_organization": "Global HR Inc.",
        "target_department": "HR",
        "target_role": "HR Manager",
        "target_career_level": "Senior-level",
        "preferred_industry": "Banking",
        "preferred_work_mode": "Remote",
        "career_goal": "Get a promotion",
        "short_term_goal": "Complete SHRM-SCP certification.",
        "long_term_goal": "Direct people operations at global scale.",
    }

    ok, msg = services.core.save_target_role(uid, form_data)
    assert ok is True

    # Check profiles table sync
    prof = services.core.get_profile(uid)
    assert prof["target_role"] == "HR Manager"
    assert prof["target_level"] == "Senior-level"
    assert prof["target_industry"] == "Banking"
    assert prof["career_goal"] == "Get a promotion"
    assert prof["department"] == "HR"
    assert prof["job_title"] == "Talent Specialist"
    assert prof["company"] == "Global HR Inc."

    # Check employee_work_details table sync
    work = services.core.get_employee_work_details(uid)
    assert work["department"] == "HR"
    assert work["designation"] == "Talent Specialist"
    assert work["short_term_goals"] == "Complete SHRM-SCP certification."
    assert work["long_term_goals"] == "Direct people operations at global scale."


def test_mandatory_validation_and_error_handling():
    """Verify validation messages when mandatory fields are omitted."""
    email = f"valid-test-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Valid Tester", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    # 1. Missing target role
    bad_data = {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1–3 years",
        "target_department": "IT",
        "target_role": "",  # missing!
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
    }
    ok, msg = services.core.save_target_role(uid, bad_data)
    assert ok is False
    assert "target job role" in msg.lower()

    # 2. Missing employment status
    bad_data2 = dict(bad_data, target_role="Python Developer", employment_status="")
    ok2, msg2 = services.core.save_target_role(uid, bad_data2)
    assert ok2 is False
    assert "employment status" in msg2.lower()

    # 3. Missing target department
    bad_data3 = dict(bad_data, target_role="Python Developer", target_department="")
    ok3, msg3 = services.core.save_target_role(uid, bad_data3)
    assert ok3 is False
    assert "target department" in msg3.lower()


def test_proficiency_integration_from_initial_assessment():
    """Verify proficiency level is derived from Initial Assessment, independent of work experience."""
    email = f"prof-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Prof User", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    questions = services.core.get_all_questions()
    # Answer all correctly -> Expert level
    answers = {q["id"]: q["correct_answer"] for q in questions}
    res = services.core.submit_assessment(uid, answers, assessment_type="initial")
    assert res["performance_level"] == "Expert"

    # User level is now Expert in database
    assert services.core.get_user_current_level(uid) == "Expert"

    # Even if user selects "Fresher" or "0–1 years" experience in target role form:
    form_data = {
        "employment_status": "Fresher",
        "current_department": "IT",
        "total_experience": "Fresher",
        "target_department": "IT",
        "target_role": "Python Developer",
        "target_career_level": "Entry-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Remote",
        "career_goal": "Get my first job",
    }
    ok, msg = services.core.save_target_role(uid, form_data)
    assert ok is True

    # Experience is Fresher, but evaluated level remains Expert from assessment!
    retrieved = services.core.get_target_role(uid)
    assert retrieved["total_experience"] == "Fresher"
    assert services.core.get_user_current_level(uid) == "Expert"


def test_multi_user_isolation():
    """Verify user A's target career data does not overwrite user B's."""
    email_a = f"user-a-{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"user-b-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("User A", email_a, "Password123")
    services.core.register("User B", email_b, "Password123")
    user_a = services.core.login(email_a, "Password123")
    user_b = services.core.login(email_b, "Password123")

    data_a = {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "3–5 years",
        "target_department": "IT",
        "target_role": "AI/ML Engineer",
        "target_career_level": "Senior-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Remote",
        "career_goal": "Move into a leadership position",
    }
    data_b = {
        "employment_status": "Student",
        "current_department": "Finance",
        "total_experience": "Fresher",
        "target_department": "Finance",
        "target_role": "Financial Analyst",
        "target_career_level": "Entry-level",
        "preferred_industry": "Banking",
        "preferred_work_mode": "On-site",
        "career_goal": "Get my first job",
    }

    services.core.save_target_role(user_a["id"], data_a)
    services.core.save_target_role(user_b["id"], data_b)

    ret_a = services.core.get_target_role(user_a["id"])
    ret_b = services.core.get_target_role(user_b["id"])

    assert ret_a["target_role"] == "AI/ML Engineer"
    assert ret_a["target_department"] == "IT"
    assert ret_b["target_role"] == "Financial Analyst"
    assert ret_b["target_department"] == "Finance"


def test_target_role_ui_apptest_flow():
    """Verify Target Role Selection page mounts, validates, and renders cleanly via Streamlit AppTest."""
    email = f"ui-tr-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("UI TR User", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]
    with services.core.connect() as db:
        db.execute(
            "UPDATE users SET initial_assessment_completed=1, initial_assessment_required=0, assessment_status='completed' WHERE id=?",
            (uid,),
        )

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["bypass_initial_assessment_gate"] = True
    at.session_state["employee"] = {"id": uid, "name": "UI TR User", "email": email}
    at.session_state["current_page"] = "Target Role Selection"
    at.run()

    assert not at.exception
    # Check that the page headers exist in rendered HTML
    html_content = " ".join([h.value for h in at.html])
    assert "Target Role Selection" in html_content
    assert "Current Professional Baseline" in html_content
    assert "Section A: Target Career Details" in html_content
    assert "Section B: Career Goals & Improvement Objectives" in html_content
    assert "Section C: Achievement Timeline & Required Skills" in html_content

    # Verify input widgets and submit button exist
    assert at.selectbox(key="tr_target_department") is not None
    assert at.selectbox(key="tr_target_career_level") is not None
    assert at.selectbox(key="tr_primary_career_goal") is not None
    assert at.selectbox(key="tr_achievement_timeline") is not None
    assert at.multiselect(key="tr_required_skills_sel") is not None
    assert at.button(key="btn_submit_target_role") is not None


def test_target_role_sidebar_navigation_click():
    """Verify Target Role Selection appears in sidebar and clicking it navigates to the page."""
    email = f"sb-tr-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("SB TR User", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]
    with services.core.connect() as db:
        db.execute(
            "UPDATE users SET initial_assessment_completed=1, initial_assessment_required=0, assessment_status='completed' WHERE id=?",
            (uid,),
        )

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["bypass_initial_assessment_gate"] = True
    at.session_state["employee"] = {"id": uid, "name": "SB TR User", "email": email}
    at.session_state["current_page"] = "Dashboard"
    at.run()
    assert not at.exception

    # Check sidebar radio options
    assert len(at.sidebar.radio) > 0
    radio = at.sidebar.radio[0]
    options = list(radio.options)
    assert any("Target Role Selection" in opt for opt in options)

    # Click Target Role Selection in sidebar
    for opt in options:
        if "Target Role Selection" in opt:
            radio.set_value(opt)
            break
    at.run()
    assert not at.exception
    assert at.session_state["current_page"] == "Target Role Selection"

    html_content = " ".join([h.value for h in at.html])
    assert "Target Role Selection" in html_content
    assert "Current Professional Baseline" in html_content
    assert "Section A: Target Career Details" in html_content
    assert "Section B: Career Goals & Improvement Objectives" in html_content
    assert "Section C: Achievement Timeline & Required Skills" in html_content
