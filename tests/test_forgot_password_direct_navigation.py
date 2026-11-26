import os
import uuid
from datetime import datetime, timedelta
import secrets
import hashlib
from streamlit.testing.v1 import AppTest
import services.core

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_req1_unregistered_email_message(capsys):
    """1. Unregistered email -> display: 'This email address is not registered. Please enter a valid registered email address.'"""
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "forgot"
    at.run()

    at.text_input(key="forgot_email_input").input("nonexistent-user-9999@domain.com")
    at.button(key="btn_forgot_submit").click()
    at.run()

    assert len(at.error) > 0
    assert at.error[0].value == "This email address is not registered. Please enter a valid registered email address."

    captured = capsys.readouterr()
    assert "Password reset URL:" not in captured.out
    assert "reset_token=" not in captured.out


def test_req2_and_8_direct_browser_navigation_no_terminal_print(capsys):
    """2. Registered email -> automatically navigate to Reset Password in the same browser.
       8. Verify that no reset URL or raw token is printed in the terminal."""
    email = f"direct-nav-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Direct Nav User", email, "InitialPass123")

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "forgot"
    at.run()

    at.text_input(key="forgot_email_input").input(email)
    at.button(key="btn_forgot_submit").click()
    at.run()

    # Verify NO terminal printing of URL or token
    captured = capsys.readouterr()
    assert "Password reset URL:" not in captured.out
    assert "reset_token=" not in captured.out

    # Verify automatic direct browser navigation to Reset Password form
    assert at.session_state["auth_tab"] == "reset"
    assert "reset_token" in at.query_params
    token_in_url = at.query_params["reset_token"]
    assert token_in_url not in captured.out

    # Reset Password page fields present
    assert at.text_input(key="reset_new_password_input") is not None
    assert at.text_input(key="reset_confirm_password_input") is not None
    assert at.button(key="btn_reset_submit") is not None


def test_req3_and_7_valid_token_reset_and_login_flow():
    """3. Valid token -> allow password reset.
       7. Successful reset -> allow login using the new password."""
    email = f"reset-success-{uuid.uuid4().hex[:8]}@example.com"
    old_pass = "InitialPass123"
    new_pass = "NewStrongPass456"
    services.core.register("Success User", email, old_pass)

    res = services.core.request_password_reset(email)
    assert res[0] is True
    raw_token = res.token

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "reset"
    at.session_state["reset_token"] = raw_token
    at.run()

    # Enter new password and confirmation
    at.text_input(key="reset_new_password_input").input(new_pass)
    at.text_input(key="reset_confirm_password_input").input(new_pass)
    at.button(key="btn_reset_submit").click()
    at.run()

    # Success message displayed and Return to Login button available
    assert len(at.success) > 0
    assert at.button(key="btn_return_to_login") is not None
    assert "reset_token" not in at.query_params

    # Click Return to Login
    at.button(key="btn_return_to_login").click()
    at.run()
    assert at.session_state["auth_tab"] == "signin"

    # Verify old password fails and new password successfully logs in
    assert services.core.login(email, old_pass) is None
    user = services.core.login(email, new_pass)
    assert user is not None
    assert user["email"] == email


def test_req4_invalid_token_error():
    """4. Invalid token -> display an appropriate error."""
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "reset"
    at.session_state["reset_token"] = "completely-invalid-token-12345"
    at.run()

    # Renders Invalid or Expired Link state
    assert at.button(key="btn_req_new_link") is not None
    assert at.button(key="link_invalid_reset_to_signin") is not None


def test_req5_expired_token_rejected():
    """5. Expired token -> reject the reset."""
    email = f"expired-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Expired User", email, "InitialPass123")
    with services.core.connect() as db:
        user_row = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        user_id = user_row["id"]

    raw_token = secrets.token_urlsafe(32)
    tok_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    # Expired 15 minutes ago
    expired_time = (datetime.now() - timedelta(minutes=15)).isoformat()
    with services.core.connect() as db:
        db.execute(
            "INSERT INTO password_resets(user_id, token_hash, expires_at, used, created_at) VALUES(?,?,?,0,?)",
            (user_id, tok_hash, expired_time, expired_time)
        )

    # Core validation rejects
    assert services.core.validate_reset_token(raw_token) is None
    ok, err_msg = services.core.reset_password(raw_token, "NewPassword123")
    assert not ok
    assert "expired" in err_msg.lower() or "invalid" in err_msg.lower()

    # UI presentation rejects
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "reset"
    at.session_state["reset_token"] = raw_token
    at.run()
    assert at.button(key="btn_req_new_link") is not None


def test_req6_already_used_token_rejected():
    """6. Already-used token -> reject reuse."""
    email = f"used-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Used User", email, "InitialPass123")
    res = services.core.request_password_reset(email)
    raw_token = res.token

    # Use it once
    ok1, _ = services.core.reset_password(raw_token, "FirstNewPass123")
    assert ok1 is True

    # Validate token rejects
    assert services.core.validate_reset_token(raw_token) is None

    # Reset attempt rejects reuse
    ok2, err2 = services.core.reset_password(raw_token, "SecondNewPass456")
    assert not ok2
    assert "expired" in err2.lower() or "invalid" in err2.lower()

    # UI presentation shows invalid/expired
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["current_page"] = "Login"
    at.session_state["auth_tab"] = "reset"
    at.session_state["reset_token"] = raw_token
    at.run()
    assert at.button(key="btn_req_new_link") is not None
