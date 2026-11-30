"""The closed volunteer form: `/send-email` refuses everything with a `410`."""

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
