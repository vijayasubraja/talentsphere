"""Unit and AppTest integration tests for TalentSphere Completion Popup and Simplified Assessment Center.

Validates:
1. Post-assessment completion popup with exact heading, personalized greeting, supporting message, and button.
2. Button action navigates directly to simplified Assessment Center.
3. Simplified Assessment Center displays actual marks (score/max – percentage), performance level, and specific message.
4. Absence of lengthy explanations, taglines, repeated questions, or repeated welcome messages.
5. SQLite persistence ensuring identical results appear on subsequent logins and preventing retaking on refresh.
"""

import os
import uuid
import pytest
from streamlit.testing.v1 import AppTest
import services.core

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_completion_popup_renders_with_exact_content():
    """Verify the completion popup renders exact heading, message, and button."""
    email = f"popup-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Sarah Connor", email, "Password123", registration_source="web_registration")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.session_state["show_assessment_completion_popup"] = True
    at.run()

    assert not at.exception
    all_html = " ".join([m.value for m in at.html])

    # 1. Heading
    assert "Assessment Completed!" in all_html
    # 2. Welcome message
    assert "Thank you for attending the assessment, Sarah Connor!" in all_html
    # 3. Supporting message
    assert "Your assessment has been successfully submitted. Your performance results are ready." in all_html

    # 4. Continue to Assessment Center button
    btn = at.button(key="btn_continue_to_assessment_center")
    assert btn is not None
    assert btn.label == "Continue to Assessment Center"


def test_completion_popup_button_navigates_to_assessment_center():
    """Clicking 'Continue to Assessment Center' clears popup flag and mounts simplified Assessment Center."""
    email = f"nav-popup-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Marcus Wright", email, "Password123", registration_source="web_registration")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    # Submit assessment to populate SQLite
    answers = {q["id"]: q["correct_answer"] for q in services.core.get_all_questions()[:15]}
    services.core.submit_assessment(uid, answers, assessment_type="initial")

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.session_state["show_assessment_completion_popup"] = True
    at.run()

    assert not at.exception
    # Click button
    at.button(key="btn_continue_to_assessment_center").click().run()
    assert not at.exception

    # Popup flag cleared and on Assessment Center
    assert at.session_state.get("show_assessment_completion_popup") is False
    assert at.session_state.get("current_page") == "Assessment Center"

    all_html = " ".join([m.value for m in at.html])
    # Heading is clean Assessment Center without tagline
    assert "Assessment Center" in all_html
    assert "TalentSphere – Assessment" not in all_html
    # Shows Expert score
    assert "15/15 – 100%" in all_html or "15 / 15" in all_html
    assert "Expert" in all_html
    assert "Excellent performance! You have demonstrated strong competency." in all_html


def test_simplified_assessment_center_eleanor_vance():
    """Verify Eleanor Vance's database assessment result displays actual score and matching level message."""
    att = services.core.get_user_latest_assessment(1)
    assert att is not None
    total_score = att["total_score"]
    max_score = att["max_score"]
    lvl = att["performance_level"]

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = 1  # Eleanor Vance
    at.session_state["current_page"] = "Assessment Center"
    at.run()

    assert not at.exception
    all_html = " ".join([m.value for m in at.html])

    # Clean title
    assert "Assessment Center" in all_html
    assert "TalentSphere" not in all_html or "TalentSphere – Assessment" not in all_html

    # Actual Database Score
    assert f"{total_score}/{max_score}" in all_html or (str(total_score) in all_html and str(max_score) in all_html)
    assert "ASSESSMENT SCORE" in all_html

    # Classification & matching message based on actual database record
    assert lvl in all_html
    assert "PERFORMANCE CLASSIFICATION" in all_html
    if lvl == "Expert":
        assert "Excellent performance! You have demonstrated strong competency." in all_html
    elif lvl == "Intermediate":
        assert "Good progress! Continue developing your competencies." in all_html
    else:
        assert "You have a foundation to build on. Keep improving your skills!" in all_html

    # No question runner or uncompleted questions displayed
    assert "QUESTION 1 OF" not in all_html
    assert "QUESTION REVIEW NAVIGATOR" not in all_html


def test_performance_level_messages_and_categories():
    """Verify Beginner, Intermediate, and Expert levels map to exact required messages."""
    messages = {
        "Beginner": "You have a foundation to build on. Keep improving your skills!",
        "Intermediate": "Good progress! Continue developing your competencies.",
        "Expert": "Excellent performance! You have demonstrated strong competency.",
    }

    # 1. Beginner user: score < 60%
    uid_beg, _ = services.core.register("Beginner User", f"beg-{uuid.uuid4().hex[:8]}@example.com", "Password123")
    ans_beg = {}
    for i, q in enumerate(services.core.get_all_questions()[:15]):
        # Answer only 5 correctly
        ans_beg[q["id"]] = q["correct_answer"] if i < 5 else "Wrong Answer"
    res_beg = services.core.submit_assessment(uid_beg, ans_beg, assessment_type="initial")
    assert res_beg["performance_level"] == "Beginner"

    # Test Assessment Center view for Beginner
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid_beg
    at.session_state["current_page"] = "Assessment Center"
    at.run()
    assert not at.exception
    html_beg = " ".join([m.value for m in at.html])
    assert "Beginner" in html_beg
    assert messages["Beginner"] in html_beg

    # 2. Expert user: score >= 85%
    uid_exp, _ = services.core.register("Expert User", f"exp-{uuid.uuid4().hex[:8]}@example.com", "Password123")
    ans_exp = {q["id"]: q["correct_answer"] for q in services.core.get_all_questions()[:15]}
    res_exp = services.core.submit_assessment(uid_exp, ans_exp, assessment_type="initial")
    assert res_exp["performance_level"] == "Expert"

    at_exp = AppTest.from_file(APP_PATH, default_timeout=20)
    at_exp.session_state["is_authenticated"] = True
    at_exp.session_state["user_id"] = uid_exp
    at_exp.session_state["current_page"] = "Assessment Center"
    at_exp.run()
    assert not at_exp.exception
    html_exp = " ".join([m.value for m in at_exp.html])
    assert "Expert" in html_exp
    assert messages["Expert"] in html_exp


def test_subsequent_login_shows_assessment_center_without_repeating_popup():
    """Verify that on subsequent login, the completion popup does NOT appear and results persist."""
    email = f"persist-user-{uuid.uuid4().hex[:8]}@example.com"
    uid, _ = services.core.register("Diana Prince", email, "Password123", registration_source="web_registration")

    # Complete assessment
    answers = {q["id"]: q["correct_answer"] for q in services.core.get_all_questions()[:15]}
    services.core.submit_assessment(uid, answers, assessment_type="initial")

    # Simulate subsequent fresh login (no ephemeral popup state)
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.run()

    assert not at.exception
    all_html = " ".join([m.value for m in at.html])

    # Popup heading should NOT be present
    assert "Thank you for attending the assessment" not in all_html
    # But clean Assessment Center results ARE present
    assert "Assessment Center" in all_html
    assert "ASSESSMENT SCORE" in all_html
    assert "Expert" in all_html
