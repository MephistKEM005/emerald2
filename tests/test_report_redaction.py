import json
import os
from pathlib import Path

from emerald2.reporting.redaction import ReportRedaction

pytest_plugins = ("pytester",)


def test_redaction_preserves_unrelated_values_and_source_data():
    policy = ReportRedaction()
    policy.configure(fields=["X-Session-Id"], paths=["/items/*/code"])
    policy.register("registered/secret", "registered/secret/long")
    data = {
        "X-SESSION-ID": "session-value",
        "items": [{"code": "private-code", "label": "visible", "amount": 42}],
        "response": {"accessToken": "token-value", "count": 1},
        "message": "Rejected registered%2Fsecret and registered/secret/long",
    }

    assert policy.value(data) == {
        "X-SESSION-ID": "***",
        "items": [{"code": "***", "label": "visible", "amount": 42}],
        "response": {"accessToken": "***", "count": 1},
        "message": "Rejected *** and ***",
    }
    assert data["items"][0]["code"] == "private-code"
    assert policy.value("private-code", ("items", "0", "code")) == "***"
    policy.reset()
    assert policy.text(data["message"]) == data["message"]


def test_allure_redacts_successful_steps_and_errors(pytester, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv(
        "PYTHONPATH",
        os.pathsep.join(filter(None, (str(root), os.getenv("PYTHONPATH")))),
    )
    pytester.makeconftest('pytest_plugins = ["emerald2.fixtures.common_fixtures"]')
    pytester.makepyfile(
        test_scenarios=r"""
import runpy
from urllib.parse import quote

import allure
import pytest
import requests

from emerald2.client_generator.gen_logic import generate_api_client
from emerald2.common_checkers.api_checkers import (
    check_error_message, check_json_schema, check_value_in_response,
)
from emerald2.common_checkers.soft_assert import SoftAssert
from emerald2.reporting.redaction import redaction


@pytest.fixture(autouse=True)
def prepare_redaction():
    redaction.configure(fields=["X-Session-Id"], paths=["/items/*/code"])
    redaction.register("SYNTHETIC/report-token")


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    generate_api_client({
        "info": {"title": "Sample"},
        "paths": {"/items/{id}": {"post": {}}},
    })
    client_type = runpy.run_path("framework/clients/api/http/sample_api_client.py")["SampleApiClient"]
    client = client_type("https://example.invalid")
    yield client
    client.close()


def test_success(api_client, monkeypatch):
    def send(session, request, **kwargs):
        assert request.headers["X-Session-Id"] == "SYNTHETIC_CUSTOM_HEADER"
        assert request.headers["X-Trace"] == "SYNTHETIC_GENERATED_DATA"
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"ok":true}'
        return response

    monkeypatch.setattr(requests.Session, "send", send)
    api_client.post_items_id(
        {"X-Session-Id": "SYNTHETIC_CUSTOM_HEADER", "X-Trace": "SYNTHETIC_GENERATED_DATA"},
        path_params={"id": 14},
        data={"accessToken": "SYNTHETIC_GENERATED_DATA", "label": "visible request"},
    )
    check_value_in_response(
        {"items": [{"code": "SYNTHETIC_CUSTOM_PATH", "label": "visible result"}]},
        {"code": "SYNTHETIC_CUSTOM_PATH", "label": "visible result"},
        "/items/0",
    )
    check_value_in_response({"accessToken": "SYNTHETIC_CHECK_ARG"}, "SYNTHETIC_CHECK_ARG", "/accessToken")


def test_different_secrets_fail():
    check_value_in_response(
        {"accessToken": "SYNTHETIC/report-token"},
        "SYNTHETIC_DIFFERENT_VALUE",
        "/accessToken",
    )


def test_error_message():
    check_error_message(
        {"message": "Rejected SYNTHETIC/report-token"},
        "accepted",
        "/message",
    )


def test_schema_error():
    check_json_schema(
        {"items": [{"accessToken": "SYNTHETIC/report-token"}]},
        {
            "properties": {"items": {"items": {"properties": {
                "accessToken": {"type": "integer"},
            }}}},
        },
    )


def test_soft_assert():
    soft = SoftAssert()
    soft.soft_assert(
        check_value_in_response,
        [{"label": "visible actual"}, "visible expected", "/label"],
        message="Check with SYNTHETIC/report-token",
    )
    soft.assert_all()


def test_transport_error(api_client, monkeypatch):
    def send(session, request, **kwargs):
        raise requests.ConnectionError(f"Network error at {request.url}")

    monkeypatch.setattr(requests.Session, "send", send)
    api_client.post_items_id({}, path_params={"id": "SYNTHETIC/report-token"})
"""
    )

    output = pytester.runpytest_subprocess(
        "-p", "no:rerunfailures", "-q", "--alluredir", "allure-results"
    )
    output.assert_outcomes(passed=1, failed=5)

    results_dir = pytester.path / "allure-results"
    text = "\n".join(path.read_text(encoding="utf-8") for path in results_dir.iterdir())
    assert "SYNTHETIC" not in text
    results = {
        result["name"]: result
        for path in results_dir.glob("*-result.json")
        if (result := json.loads(path.read_text(encoding="utf-8")))
    }
    success = results["test_success"]
    assert success["status"] == "passed"
    assert success["steps"][0]["name"] == "POST /items/{id}"
    assert all(not step.get("parameters") for step in success["steps"])
    for label in (
        "visible request",
        "visible result",
        "visible actual",
        "visible expected",
    ):
        assert label in text

    mismatch = results["test_different_secrets_fail"]["statusDetails"]["message"]
    assert mismatch == "AssertionError: Values differ at '/accessToken'"
    assert "Rejected ***" in results["test_error_message"]["statusDetails"]["message"]
    schema_error = results["test_schema_error"]["statusDetails"]
    assert "ValidationError" in schema_error["message"]
    assert "/items/0/accessToken" in schema_error["message"]
    assert "type" in schema_error["message"]
    schema_attachment = results["test_schema_error"]["steps"][0]["attachments"][0]
    schema_details = json.loads((results_dir / schema_attachment["source"]).read_text())
    assert schema_details["expected"] == "integer"
    assert schema_details["actual"] == "***"
    assert "Check with ***" in results["test_soft_assert"]["statusDetails"]["message"]
    transport = results["test_transport_error"]
    location = "Network error at https://example.invalid/items/***"
    assert location in transport["statusDetails"]["trace"]
    assert location in transport["steps"][0]["statusDetails"]["message"]
