import importlib
import json
from pathlib import Path

import pytest
import requests
from jsonschema import ValidationError
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Table, event, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from emerald2.client_generator import gen_logic
from emerald2.common_actions import copy_archetype_files
from emerald2.common_checkers.api_checkers import (
    check_json_schema,
    check_value_in_response,
)
from emerald2.common_checkers.screenshot_checker import ScreenshotCheckers
from emerald2.common_checkers.soft_assert import SoftAssert
from emerald2.common_helpers.secrets import get_setting
from emerald2.database.sql_db_client import SqlDBClient
from emerald2.http_api.base_http_api_client import BaseHttpApiClient
from emerald2.http_api.log_to_allure import request_details
from emerald2.reporting import service
from emerald2.utilities.screenshot import Screenshot


def test_http_transport(monkeypatch):
    client = BaseHttpApiClient(
        "https://example.test/", {"Authorization": "Bearer secret", "X-Trace": "base"}
    )
    sent = []

    def send(session, request, **kwargs):
        sent.append((request, kwargs))
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"ok":true}'
        response.request = request
        return response

    monkeypatch.setattr(requests.Session, "send", send)
    client.session.cookies.set("auth", "private")

    class Data(BaseModel):
        item_id: int = Field(alias="itemId")

    assert client.post(
        "/items", data=Data(itemId=2), headers={"x-trace": "override"}
    ) == {"ok": True}
    request, options = sent[-1]
    assert request.url == "https://example.test/items"
    assert request.headers["X-Trace"] == "override"
    assert client.session.headers["X-Trace"] == "base"
    assert json.loads(request.body) == {"itemId": 2}
    assert request_details(request)["headers"]["Authorization"] == "***"
    assert options["verify"] is False and options["timeout"] == 10

    client.request("GET", "/items/{id}", path_params={"id": "a/b"})
    assert sent[-1][0].url == "https://example.test/items/a%2Fb"

    client.post(
        "/upload",
        files={"file": ("sample.txt", b"file content")},
        use_guest_session=True,
        verify=True,
    )
    request, options = sent[-1]
    assert "Authorization" not in request.headers and "Cookie" not in request.headers
    assert request.headers["Content-Type"].startswith("multipart/form-data; boundary=")
    assert options["verify"] is True
    client.close()


def test_sql_transaction_and_shape(tmp_path):
    client = SqlDBClient(f"sqlite:///{tmp_path / 'test.sqlite'}")
    client.db_manager.connect()
    items = Table(
        "items",
        client.metadata,
        Column("id", Integer, primary_key=True),
        Column("data", String),
    )
    details = Table(
        "details", client.metadata, Column("item_id", Integer), Column("label", String)
    )
    client.metadata.create_all(client.db_manager.engine)
    client.insert_new_row(items, id=1, data='{"valid":true}')
    client.insert_new_row(details, item_id=1, label="one")
    with pytest.raises(IntegrityError):
        client.insert_new_row(items, id=1)
    assert client.select_rows_from_table(items, items.c.id == 1) == [
        {"id": 1, "data": {"valid": True}}
    ]
    assert client.select_with_join(
        items,
        details,
        (items.c.id, details.c.item_id),
        [items.c.id, details.c.label],
        {"label": "one"},
    ) == [{"id": 1, "label": "one"}]
    client.update_table_row(items, items.c.id == 1, data=None)
    assert client.select_rows_from_table(items, items.c.id == 1) == [{"id": 1}]
    client.delete_row_from_table(items, items.c.id == 1)
    with client.db_manager.engine.connect() as connection:
        assert connection.execute(select(items)).all() == []
    client.db_manager.close()


def test_sql_select_distinguishes_empty_results_from_errors():
    client = SqlDBClient("sqlite:///:memory:")
    items = Table(
        "items",
        client.metadata,
        Column("id", Integer, primary_key=True),
        Column("data", String),
    )
    details = Table("details", client.metadata, Column("item_id", Integer))
    condition = items.c.id == 1

    def select_joined_data():
        return client.select_with_join(
            items, details, (items.c.id, details.c.item_id), [items.c.data]
        )

    with pytest.raises(RuntimeError, match=r"Call db_manager\.connect\(\)"):
        client.select_rows_from_table(items, condition)
    with pytest.raises(RuntimeError, match=r"Call db_manager\.connect\(\)"):
        select_joined_data()

    client.db_manager.connect()
    try:
        items.create(client.db_manager.engine)
        client.insert_new_row(items, id=1, data=None)
        assert client.select_rows_from_table(items, items.c.id == 2) == []

        with pytest.raises(OperationalError):
            select_joined_data()
        details.create(client.db_manager.engine)
        assert select_joined_data() == []
        client.insert_new_row(details, item_id=1)
        assert select_joined_data() == [{}]

        items.drop(client.db_manager.engine)
        with pytest.raises(OperationalError):
            client.select_rows_from_table(items, condition)
        items.create(client.db_manager.engine)
        assert client.select_rows_from_table(items, condition) == []
    finally:
        client.db_manager.close()


@pytest.mark.parametrize("phase", ["fetch", "commit"])
def test_sql_select_propagates_late_errors(phase):
    client = SqlDBClient("sqlite:///:memory:")
    items = Table("items", client.metadata, Column("id", Integer, primary_key=True))
    failure = SQLAlchemyError(f"simulated {phase} error")

    def fail_after_first_row(state):
        rows = state.invoke_statement()
        yield next(rows)
        raise failure

    def fail_before_commit(session):
        raise failure

    client.db_manager.connect()
    try:
        items.create(client.db_manager.engine)
        client.insert_new_row(items, id=1)
        factory = client.db_manager.SessionLocal
        if phase == "fetch":
            event.listen(factory, "do_orm_execute", fail_after_first_row, retval=True)
        else:
            event.listen(factory, "before_commit", fail_before_commit)

        with pytest.raises(SQLAlchemyError) as exc_info:
            client.select_rows_from_table(items, items.c.id == 1)
        assert exc_info.value is failure
    finally:
        client.db_manager.close()


def test_archetypes_preserve_existing_files(tmp_path):
    for kind in ("http", "ui"):
        project = tmp_path / kind
        copy_archetype_files(kind, project)
        for relative in (
            ".github/workflows/tests.yml",
            ".env.example",
            ".gitignore",
            "pytest.ini",
        ):
            assert (project / relative).is_file()
        config = project / "config.py"
        config.write_text("# local config\n")
        copy_archetype_files(kind, project)
        assert config.read_text() == "# local config\n"


def test_generated_contract(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    item_schema = {"$ref": "#/components/schemas/Item"}

    def json_content(schema):
        return {"content": {"application/json; v=1.0": {"schema": schema}}}

    document = {
        "info": {"title": "Catalog"},
        "paths": {
            "/items": {
                "get": {
                    "tags": ["Items"],
                    "parameters": [{"in": "query", "name": "limit"}],
                    "responses": {
                        "200": json_content(
                            {"type": "array", "items": item_schema, "minItems": 1}
                        )
                    },
                },
                "post": {
                    "tags": ["Items"],
                    "requestBody": json_content(item_schema),
                    "responses": {"200": json_content(item_schema)},
                },
            },
            "/items/{id}": {
                "get": {
                    "tags": ["Items"],
                    "responses": {"200": json_content(item_schema)},
                },
                "delete": {
                    "tags": ["Items"],
                    "responses": {"200": {"description": "Success"}},
                },
            },
        },
    }
    gen_logic.generate_api_client(document)
    gen_logic.generate_handlers_entities(document)
    model = Path("framework/data/models/catalog_models/catalog_model.py")
    model.write_text(
        "from pydantic import BaseModel\n\nclass Item(BaseModel):\n    id: int\n"
    )
    gen_logic.generate_smoke_tests(document, need_tags=True)
    monkeypatch.syspath_prepend(str(tmp_path))
    generated = importlib.import_module("framework.clients.api.http.catalog_api_client")
    handlers = importlib.import_module(
        "framework.data.entities.system_entities.handlers_info.catalog_handlers_info"
    )
    client = generated.CatalogApiClient("https://example.test")
    expected = ("get", "/items/{id}", {"headers": {}, "path_params": {"id": 1}})
    monkeypatch.setattr(client, "request", lambda *args, **kwargs: (*args, kwargs))
    assert client.get_items_id(headers={}, path_params={"id": 1}) == expected
    assert handlers.get_items_id.response_model_200.__name__ == "Item"
    assert handlers.post_items.response_model_200 is handlers.post_items.request_model
    assert handlers.post_items.query_params == {}
    assert handlers.get_items.query_params == {"limit": False}
    assert handlers.get_items.request_model is None
    assert handlers.delete_items_id.response_model_200 is None
    array_schema = handlers.get_items.response_model_200
    check_json_schema([{"id": 1}], array_schema)
    for bad_response in ({"id": 1}, [{"id": "bad"}], []):
        with pytest.raises(ValidationError):
            check_json_schema(bad_response, array_schema)
    smoke = Path("tests/items/test_get_items_id.py")
    assert "pytest.mark.skip" in smoke.read_text()
    smoke.write_text("# Keep this test")
    gen_logic.generate_smoke_tests(document, need_tags=True)
    assert smoke.read_text() == "# Keep this test"


def test_helpers_and_screenshot(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("EMERALD2_TEST_SECRET=file\n")
    monkeypatch.setenv("EMERALD2_TEST_SECRET", "")
    assert get_setting("EMERALD2_TEST_SECRET") == ""
    monkeypatch.delenv("EMERALD2_TEST_SECRET")
    assert get_setting("EMERALD2_TEST_SECRET") == "file"
    check_value_in_response({"items": [{"": 4}]}, 4, "/items/0/")
    errors = SoftAssert()
    errors.soft_assert(
        check_value_in_response, [3, "/value"], [{"value": 1}, {"value": 2}]
    )
    with pytest.raises(AssertionError, match=r"count: \[2\]"):
        errors.assert_all()
    expected = Screenshot("expected", tmp_path)
    actual = Screenshot("actual", tmp_path)
    Image.new("RGB", (8, 8), "black").save(expected.path)
    Image.new("RGB", (4, 4), "black").save(actual.path)
    ScreenshotCheckers.check_screenshots_are_equal(actual, expected)
    with Image.open(actual.path) as resized:
        assert resized.size == (8, 8)
    Image.new("RGB", (8, 8), "white").save(actual.path)
    with pytest.raises(pytest.fail.Exception):
        ScreenshotCheckers.check_screenshots_are_equal(actual, expected)
    assert (tmp_path / expected.name_for_gif).exists()
    assert (tmp_path / "diff_expected.png").exists()


def test_reporting_login_and_notify(monkeypatch, tmp_path):
    names = {
        "ALLURE_SERVER_URL": "https://allure.example.test/allure-docker-service",
        "ALLURE_PROJECT_ID": "project",
        "ALLURE_USERNAME": "user",
        "ALLURE_PASSWORD": "pass",
        "TELEGRAM_BOT_TOKEN": "token",
        "TELEGRAM_CHAT_ID": "chat",
    }
    for key, value in names.items():
        monkeypatch.setenv(key, value)
    for index, status in enumerate(("failed", "passed"), start=1):
        (tmp_path / f"{index}-result.json").write_text(
            json.dumps(
                {
                    "historyId": "test",
                    "status": status,
                    "stop": index,
                }
            )
        )
    calls = []

    def send(session, method, url, **kwargs):
        endpoint = url.rsplit("/", 1)[-1]
        calls.append(endpoint)
        response = requests.Response()
        response.status_code = 200
        if endpoint == "login":
            session.cookies.set("access_token_cookie", "jwt")
            session.cookies.set("csrf_access_token", "csrf")
        if endpoint == "send-results":
            assert kwargs["headers"] == {"X-CSRF-TOKEN": "csrf"}
            assert len(kwargs["files"]) == 2
        response._content = (
            b'{"data":{"report_url":"https://allure.example.test/report"}}'
        )
        return response

    def telegram(url, *, json, timeout):
        calls.append(url.rsplit("/", 1)[-1])
        assert "passed: 1" in json["text"]
        assert "https://allure.example.test/report" in json["text"]
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"ok": true}'
        return response

    monkeypatch.setattr(requests.Session, "request", send)
    monkeypatch.setattr(requests, "post", telegram)
    url = service.publish(tmp_path)
    service.notify(tmp_path, 0, "test", report_url=url)
    assert calls == [
        "login",
        "clean-results",
        "send-results",
        "generate-report",
        "sendMessage",
    ]
