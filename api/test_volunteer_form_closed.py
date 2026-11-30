"""The closed volunteer form: `/send-email` refuses everything with a `410`."""

import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

import api.app as app_module


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "_VOLUNTEER_FORM_OPEN", False)
    return app_module.app.test_client()


_VALID_SUBMISSION = {"firstName": "Alex", "email": "alex@example.com", "referralCode": ""}


def test_closed_form_refuses_a_valid_submission_without_doing_any_work(client):
    with (
        mock.patch.object(app_module, "send_submission_email") as notify,
        mock.patch.object(app_module, "send_confirmation_email") as confirm,
        mock.patch.object(app_module, "append_row") as append,
        mock.patch.object(app_module, "_consume_rate_limit") as limiter,
    ):
        response = client.post("/send-email", json=_VALID_SUBMISSION)

    assert response.status_code == 410
    assert response.get_json() == {"error": app_module._VOLUNTEER_FORM_CLOSED_MESSAGE}
    notify.assert_not_called()
    confirm.assert_not_called()
    append.assert_not_called()
    limiter.assert_not_called()


def test_closed_form_refuses_form_encoded_posts_too(client):
    response = client.post("/send-email", data=_VALID_SUBMISSION)

    assert response.status_code == 410


def test_closed_form_still_answers_preflight(client):
    assert client.options("/send-email").status_code == 204


def test_closed_form_leaves_yard_sign_alone(client):
    with mock.patch.object(app_module, "_consume_rate_limit", return_value=(60, "burst")):
        response = client.post("/yard-sign", json={})

    assert response.status_code == 429


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, "False"), ("false", "False"), ("true", "True")],
)
def test_the_environment_decides_whether_the_form_is_open(value, expected):
    # In a fresh interpreter, because the flag is read at import and every other
    # test patches it: without this, the suite would still pass if the default
    # flipped to open or the variable stopped being read. Same pattern as the
    # import-time tests in test_config.py.
    env = dict(os.environ, EMAIL_ADDRESS="a@b.com", EMAIL_PASSWORD="x")
    env.pop("VOLUNTEER_FORM_OPEN", None)
    if value is not None:
        env["VOLUNTEER_FORM_OPEN"] = value

    result = subprocess.run(
        [sys.executable, "-c", "import api.app as m; print(m._VOLUNTEER_FORM_OPEN)"],
        env=env,
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected
