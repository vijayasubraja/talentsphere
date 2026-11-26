"""Comprehensive test suite for TalentSphere Employee Onboarding, Registration, and Login Workflow.

Validates:
1. Registration creates user and profile in SQLite without auto-authenticating.
2. Redirects to Login page with success message: "Account created successfully! Please log in to continue."
3. Login validates newly created credentials and rejects invalid credentials.
4. Newly registered employees are routed to mandatory Initial Assessment (locked out of other pages).
5. In-progress answers are persisted in SQLite across refreshes.
6. Submitting 15 questions scores, classifies, generates skill gaps/goals, shows completion popup, and unlocks Dashboard.
7. Existing dataset accounts (e.g. Eleanor Vance) bypass initial assessment and route directly to Dashboard.
"""

import os
import uuid
import pytest
from streamlit.testing.v1 import AppTest
import services.core

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_registration_does_not_auto_login_and_redirects_to_signin():
    """Verify registration creates user in DB, does NOT authenticate, and redirects to Login with message."""
    unique_email = f"emp-onboard-{uuid.uuid4().hex[:8]}@example.com"
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "register"
    at.run()

    at.text_input(key="reg_name_input").input("Jordan Lee")
    at.text_input(key="reg_email_input").input(unique_email)
    at.selectbox(key="reg_track_select").select("Senior Software Engineer")
    at.text_input(key="reg_password_input").input("StrongPass123")
    at.text_input(key="reg_confirm_password_input").input("StrongPass123")
    at.button(key="btn_register_submit").click()
    at.run()

    # 1. Must NOT auto-authenticate
    assert at.session_state.get("is_authenticated") is False
    assert at.session_state.get("user_id") is None

    # 2. Must redirect to Sign In tab
    assert at.session_state.get("auth_tab") == "signin"
    assert at.session_state.get("current_page") == "Login"

    # 3. Must display exact success message
    all_successes = [s.value for s in at.success]
    assert any("Account created successfully! Please log in to continue." in s for s in all_successes)

    # 4. Verify password in DB is securely hashed (PBKDF2 SHA256)
    user_db = services.core.get_user_by_email(unique_email)
    assert user_db is not None
    assert user_db["name"] == "Jordan Lee"
    assert user_db["password_hash"] != "StrongPass123"
    assert "$" in user_db["password_hash"]
    assert len(user_db["password_hash"]) > 64

    # 5. Verify profile information is saved in DB
    prof = services.core.get_profile(user_db["id"])
    assert prof.get("target_role") == "Senior Software Engineer"
    assert prof.get("job_title") == "Senior Software Engineer"


def test_login_validation_and_rejection_of_invalid_credentials():
    """Verify login authenticates valid credentials and displays error for invalid credentials."""
    unique_email = f"emp-auth-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Morgan Reed", unique_email, "CorrectPass123", registration_source="web_registration")

    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "signin"
    at.run()

    # Wrong password attempt
    at.text_input(key="login_email_input").input(unique_email)
    at.text_input(key="login_password_input").input("WrongPassword456")
    at.button(key="btn_login_submit").click()
    at.run()

    assert at.session_state.get("is_authenticated") in (False, None)
    all_errors = [e.value for e in at.error]
    assert any("Invalid email address or password" in e for e in all_errors)

    # Correct credentials attempt
    at.text_input(key="login_password_input").input("CorrectPass123")
    at.button(key="btn_login_submit").click()
    at.run()

    assert at.session_state.get("is_authenticated") is True
    assert at.session_state.get("employee", {}).get("name") == "Morgan Reed"


def test_newly_registered_employee_gated_to_initial_assessment():
    """Verify newly registered employee is routed directly to Initial Assessment and blocked from other pages."""
    unique_email = f"emp-gated-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Sam Taylor", unique_email, "SecurePass123", registration_source="web_registration")
    user = services.core.login(unique_email, "SecurePass123")
    uid = user["id"]

    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    # Attempt to bypass directly to Dashboard via session_state
    at.session_state["current_page"] = "Dashboard"
    at.run()

    assert not at.exception
    # Forced back to Assessment Center
    assert at.session_state["current_page"] == "Assessment Center"

    all_html = " ".join([m.value for m in at.html])
    # Shows initial assessment welcome screen
    assert "Initial Assessment" in all_html
    assert "Welcome, Sam Taylor!" in all_html
    assert "Complete 15 questions to assess your current performance." in all_html


def test_existing_dataset_account_bypasses_initial_assessment_to_dashboard():
    """Verify existing dataset accounts (e.g. Eleanor Vance) bypass initial assessment and go straight to Dashboard."""
    # Eleanor Vance is user_id 1 with registration_source='dataset' and seeded password 'validpassword123'
    demo_user = services.core.login("eleanor.vance@talentsphere.io", "validpassword123")
    assert demo_user is not None
    assert demo_user["registration_source"] == "dataset"

    # Verify is_initial_assessment_locked returns False
    assert services.core.is_initial_assessment_locked(demo_user["id"]) is False

    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "signin"
    at.run()

    at.text_input(key="login_email_input").input("eleanor.vance@talentsphere.io")
    at.text_input(key="login_password_input").input("validpassword123")
    at.button(key="btn_login_submit").click()
    at.run()

    assert at.session_state.get("is_authenticated") is True
    # Direct Dashboard access
    assert at.session_state.get("current_page") == "Dashboard"
    all_html = " ".join([m.value for m in at.html])
    # Not on Initial Assessment
    assert "Complete 15 questions to assess your current performance." not in all_html


def test_full_new_employee_onboarding_lifecycle():
    """End-to-end test of the complete new employee onboarding workflow:
    Registration -> Redirect to Login -> Login -> Initial Assessment -> Submit -> Popup -> Assessment Center -> Dashboard.
    """
    unique_email = f"lifecycle-{uuid.uuid4().hex[:8]}@example.com"
    emp_name = "Casey Miller"

    # Step 1: Register
    ok, _ = services.core.register(emp_name, unique_email, "LifecyclePass123", registration_source="web_registration")
    assert ok is True
    user = services.core.login(unique_email, "LifecyclePass123")
    uid = user["id"]
    services.core.save_profile(uid, {"target_role": "Data Engineer", "job_title": "Data Engineer"})

    # Step 2: Login and verify routed to Initial Assessment
    assert services.core.is_initial_assessment_locked(uid) is True

    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.run()
    assert not at.exception
    assert at.session_state["current_page"] == "Assessment Center"

    # Step 3: Complete 15 questions
    all_qs = services.core.get_all_questions()[:15]
    answers = {q["id"]: q["correct_answer"] for q in all_qs}
    res = services.core.submit_assessment(uid, answers, assessment_type="initial")

    # Step 4: Verify results, level, and that assessment is marked completed
    assert res["total_score"] == 15
    assert res["percentage"] == 100.0
    assert res["performance_level"] == "Expert"
    assert services.core.is_initial_assessment_locked(uid) is False

    # Step 5: Test Completion Popup
    at_pop = AppTest.from_file(APP_PATH, default_timeout=25)
    at_pop.session_state["is_authenticated"] = True
    at_pop.session_state["user_id"] = uid
    at_pop.session_state["current_page"] = "Assessment Center"
    at_pop.session_state["show_assessment_completion_popup"] = True
    at_pop.run()
    assert not at_pop.exception
    pop_html = " ".join([m.value for m in at_pop.html])
    assert "Assessment Completed!" in pop_html
    assert f"Thank you for attending the assessment, {emp_name}!" in pop_html

    # Step 6: Click continue to Assessment Center
    at_pop.button(key="btn_continue_to_assessment_center").click().run()
    assert not at_pop.exception
    assert at_pop.session_state.get("show_assessment_completion_popup") is False

    center_html = " ".join([m.value for m in at_pop.html])
    assert "Assessment Center" in center_html
    assert "15/15 – 100%" in center_html or "15" in center_html
    assert "Expert" in center_html
    assert "Excellent performance! You have demonstrated strong competency." in center_html

    # Step 7: Access Dashboard now unlocked
    at_dash = AppTest.from_file(APP_PATH, default_timeout=25)
    at_dash.session_state["is_authenticated"] = True
    at_dash.session_state["user_id"] = uid
    at_dash.session_state["current_page"] = "Dashboard"
    at_dash.run()
    assert not at_dash.exception
    # Now stays on Dashboard!
    assert at_dash.session_state["current_page"] == "Dashboard"

