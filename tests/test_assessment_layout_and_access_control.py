"""Test suite verifying:
1. MCQ Options 2x2 Grid Layout & neon styling.
2. Account Settings visibility and chevron behavior in sidebar.
3. Locked application navigation during initial assessment for newly registered users.
4. Correct dataset user direct Dashboard login vs newly registered user assessment gating.
"""

from __future__ import annotations
import uuid
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
import services.core
from components.styles import get_dark_theme_css, get_custom_css
from views.assessment_view import _get_assessment_neon_css

APP_PATH = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture(autouse=True)
def setup_db():
    services.core.init_db()


def test_mcq_2x2_grid_layout_css():
    """Requirement 1: Verify MCQ options are styled in a 2x2 grid on desktop and 1-column on mobile."""
    css = _get_assessment_neon_css()

    # Verify grid template with 2 equal columns on desktop
    assert 'grid-template-columns: repeat(2, minmax(0, 1fr))' in css
    assert 'grid-auto-rows: 1fr' in css

    # Verify responsive single-column layout for mobile
    assert '@media (max-width: 768px)' in css
    assert 'grid-template-columns: 1fr' in css

    # Verify radio container selector targets init_q_radio
    assert 'st-key-init_q_radio_' in css

    # Verify option box sizing & equal dimensions
    assert 'min-height: 110px' in css
    assert 'display: flex' in css
    assert 'box-sizing: border-box' in css

    # Verify hidden radio circle
    assert 'label div:first-child' in css
    assert 'display: none !important' in css

    # Verify neon glow effects for options
    assert 'box-shadow' in css
    assert 'border: 2px solid #00D2FF' in css  # checked neon border


def test_account_settings_visibility_and_chevron_styling():
    """Requirement 2: Verify Account Settings section visibility, Lucide icons, chevron rotation, and scrolling."""
    css = get_dark_theme_css()

    # Settings outline icon on ::before
    assert 'div[data-testid="stPopover"] > button::before' in css
    assert 'M12.22 2h-.44a2 2 0 0 0-2 2' in css

    # Chevron down icon on ::after
    assert 'div[data-testid="stPopover"] > button::after' in css
    assert 'm6 9 6 6 6-6' in css

    # Chevron rotation when expanded
    assert 'div[data-testid="stPopover"] > button[aria-expanded="true"]::after' in css
    assert 'transform: rotate(180deg)' in css

    # Sidebar scrolling safeguards (padding-bottom and overflow-y)
    assert 'section[data-testid="stSidebar"] [data-testid="stSidebarContent"]' in css
    assert 'padding-bottom: 3.5rem' in css

    # Popover body dark theme & max-height
    assert 'div[data-testid="stPopoverBody"]' in css
    assert 'max-height: calc(100vh - 120px)' in css


def test_dataset_user_direct_dashboard_access():
    """Requirement 4: Verify existing dataset user lands directly on Dashboard without assessment redirect."""
    with services.core.connect() as db:
        user = db.execute("SELECT * FROM users WHERE registration_source='dataset' AND role='employee' LIMIT 1").fetchone()

    assert user is not None
    uid = user["id"]
    assert user["registration_source"] == "dataset"
    assert user["initial_assessment_required"] == 0
    assert user["initial_assessment_completed"] == 1

    # Check lock status
    assert services.core.is_initial_assessment_locked(uid) is False

    # Run Streamlit AppTest as dataset user
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Dashboard"
    at.run()
    assert not at.exception
    # Should stay on Dashboard
    assert at.session_state["current_page"] == "Dashboard"


def test_newly_registered_user_locked_into_initial_assessment():
    """Requirement 3 & 4: Newly registered employee is locked inside Initial Assessment."""
    email = f"newly-reg-{uuid.uuid4().hex[:8]}@example.com"
    ok, _ = services.core.register("Fresh Employee", email, "Password123", registration_source="web_registration")
    assert ok is True

    user = services.core.login(email, "Password123")
    assert user is not None
    assert user["registration_source"] == "web_registration"
    assert user["initial_assessment_required"] == 1
    assert user["initial_assessment_completed"] == 0
    assert user["assessment_status"] == "pending"

    uid = user["id"]
    # Verify locked flag
    assert services.core.is_initial_assessment_locked(uid) is True

    # Test URL bypass attempt (e.g. ?page=Dashboard)
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Dashboard"
    at.run()
    assert not at.exception

    # Guard must force redirect to Assessment Center
    assert at.session_state["current_page"] == "Assessment Center"


def test_assessment_progress_persistence_across_refresh():
    """Requirement 3: Answers and index are preserved in SQLite across browser reloads."""
    email = f"persist-test-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Persist Employee", email, "Password123", registration_source="web_registration")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    # Save progress
    partial_answers = {1: "Option A", 2: "Option B", 3: "Option C"}
    services.core.save_assessment_progress(uid, partial_answers, current_index=3)

    # Retrieve progress
    loaded_answers, loaded_idx = services.core.get_assessment_progress(uid)
    assert loaded_answers == partial_answers
    assert loaded_idx == 3

    # Clean up on submit
    services.core.clear_assessment_progress(uid)
    empty_answers, empty_idx = services.core.get_assessment_progress(uid)
    assert empty_answers == {}
    assert empty_idx == 0


def test_assessment_completion_permanently_unlocks_navigation():
    """Requirement 3: After submitting all 15 questions, navigation is permanently unlocked."""
    email = f"unlock-test-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Unlock Employee", email, "Password123", registration_source="web_registration")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    assert services.core.is_initial_assessment_locked(uid) is True

    # Submit all 15 questions
    questions = services.core.get_all_questions()[:15]
    answers = {q["id"]: q["options"][0] for q in questions}
    res = services.core.submit_assessment(uid, answers, assessment_type="initial")

    assert res["total_score"] >= 0

    # User is no longer locked
    assert services.core.is_initial_assessment_locked(uid) is False

    # Database flags updated
    status = services.core.get_user_assessment_status(uid)
    assert status == "completed"

    updated_user = services.core.get_user_by_id(uid)
    assert updated_user["initial_assessment_completed"] == 1
    assert updated_user["assessment_status"] == "completed"
    assert updated_user["assessment_completed_at"] is not None
