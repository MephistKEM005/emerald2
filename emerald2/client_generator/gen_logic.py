import re
import subprocess
import sys
from pathlib import Path

from emerald2.common_actions import camel_to_snake_case

CLIENTS = Path("framework/clients/api/http")
FIXTURES = Path("framework/data/fixtures/api_fixtures.py")
HANDLERS = Path("framework/data/entities/system_entities/handlers_info")
MODELS = Path("framework/data/models")
METHODS = {"get", "post", "put", "delete", "patch", "head", "options", "trace"}
MODEL_METHODS = {"get", "post", "put", "delete", "patch"}


def generate_method_name(uri):
    return re.sub(r"[^a-zA-Z0-9_]", "", uri.removeprefix("/").lower().replace("/", "_"))


def generate_api_client_name(document):
    return document["info"]["title"].lower().replace(" ", "_").replace(".", "_")


def _pascal(words):
    return re.sub(
        r"[^a-zA-Z0-9]", "", "".join(word[:1].upper() + word[1:] for word in words)
    )


def _operations(path_item):
    return (
        (method, operation)
        for method, operation in path_item.items()
        if method in METHODS
    )


def _write(path, source, preserve=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if preserve and path.exists():
        return False
    try:
        compile(source, str(path), "exec")
    except SyntaxError as error:
        raise ValueError(f"Generated invalid Python for {path}: {error.msg}") from error
    path.write_text(source, encoding="utf-8")
    return True


def _format(paths):
    if paths:
        subprocess.run(
            [sys.executable, "-m", "ruff", "format", *map(str, paths)], check=True
        )


def generate_api_client(document):
    name = generate_api_client_name(document)
    class_name = _pascal(document["info"]["title"].split(" ")) + "ApiClient"
    file = CLIENTS / f"{name}_api_client.py"
    source = [
        "import allure",
        "from emerald2.http_api.base_http_api_client import BaseHttpApiClient",
        "",
        f"class {class_name}(BaseHttpApiClient):",
        "    def __init__(self, service_url: str, **kwargs):",
        "        super().__init__(service_url)",
    ]
    names = set()
    for route, item in document["paths"].items():
        for method, _ in _operations(item):
            function = f"{method}_{generate_method_name(route)}"
            if function in names:
                raise ValueError(f"Duplicate method {function} at {route}")
            names.add(function)
            source += [
                "",
                f"    @allure.step({f'{method.upper()} {route}'!r})",
                f"    def {function}(self, headers: dict, **kwargs):",
                f"        return self.request({method!r}, {route!r}, headers=headers, **kwargs)",
            ]
    _write(file, "\n".join(source) + "\n")
    fixture_name = f"{name}_api_client"
    existing = FIXTURES.read_text(encoding="utf-8") if FIXTURES.exists() else ""
    changed = [file]
    if not re.search(
        rf"^def {re.escape(fixture_name)}\(", existing, flags=re.MULTILINE
    ):
        _write(
            FIXTURES,
            existing.rstrip()
            + f"""

import pytest
from framework.clients.api.http.{name}_api_client import {class_name}


@pytest.fixture(scope="function")
def {fixture_name}(service_url):
    with_client = {class_name}(service_url=service_url)
    try:
        yield with_client
    finally:
        with_client.close()
""",
        )
        changed.append(FIXTURES)
    _format(changed)


def _metadata(item, model_module):
    responses = {}
    request_model = None
    has_missing_request = False
    query = {}
    for method, operation in _operations(item):
        for param in operation.get("parameters", []):
            if param.get("in") == "query":
                query[param["name"]] = param.get("required", False)
        if method not in MODEL_METHODS:
            continue
        schema = (
            operation.get("requestBody", {})
            .get("content", {})
            .get("application/json", {})
            .get("schema", {})
        )
        ref = schema.get("$ref")
        if not ref:
            has_missing_request = True
        elif not has_missing_request:
            request_model = ref.rsplit("/", 1)[-1]
        for status, response in operation.get("responses", {}).items():
            if not str(status).isdigit():
                continue
            for media in response.get("content", {}).values():
                ref = media.get("schema", {}).get("$ref")
                if ref:
                    responses[int(status)] = ref.rsplit("/", 1)[-1]
    expression = (
        "{"
        + ", ".join(
            f"{status}: {model_module}.{responses[status]}"
            for status in sorted(responses)
        )
        + "}"
    )
    request = (
        f"{model_module}.{request_model}"
        if request_model and not has_missing_request
        else "None"
    )
    return expression, request, query


def _parameter_model(document, location, class_name, normalize):
    fields = {}
    for item in document["paths"].values():
        for _, operation in _operations(item):
            for parameter in operation.get("parameters", []):
                if parameter.get("in") == location:
                    fields[normalize(parameter["name"])] = parameter["name"]
    source = [
        "from pydantic import BaseModel, ConfigDict, Field",
        "",
        f"class {class_name}(BaseModel):",
        "    model_config = ConfigDict(populate_by_name=True)",
    ]
    source.extend(
        f"    {name}: str | None = Field(None, alias={original!r})"
        for name, original in fields.items()
    )
    if location == "header":
        source += [
            "",
            "    def __repr__(self):",
            "        from pathlib import Path",
            "        import sys",
            "        return f'Headers from {Path(sys.argv[0]).name}'",
            "",
            "    __str__ = __repr__",
        ]
    return "\n".join(source) + "\n"


def generate_handlers_entities(document):
    name = generate_api_client_name(document)
    module = f"{name}_model"
    source = [
        "from emerald2.handler_info import HandlerInfo",
        f"from framework.data.models.{name}_models import {module}",
        "",
    ]
    placeholders = ["# Define request model instances for project scenarios here.", ""]
    for route, item in document["paths"].items():
        responses, request, query = _metadata(item, module)
        for method, _ in _operations(item):
            function = f"{method}_{generate_method_name(route)}"
            source.append(
                f"{function} = HandlerInfo(path={route!r}, response_models={responses}, "
                f"request_model={request}, query_params={query!r})"
            )
            if method != "get":
                placeholders += [f"# region test_{function}", "# endregion", ""]
    file = HANDLERS / f"{name}_handlers_info.py"
    _write(file, "\n".join(source) + "\n")
    model_dir = MODELS / f"{name}_models"
    _write(
        model_dir / f"{name}_request_models.py", "\n".join(placeholders), preserve=True
    )
    _write(
        model_dir / f"{name}_headers_model.py",
        _parameter_model(
            document, "header", "Headers", lambda key: key.lower().replace("-", "_")
        ),
        preserve=True,
    )
    _write(
        model_dir / f"{name}_query_model.py",
        _parameter_model(document, "query", "Query", camel_to_snake_case),
        preserve=True,
    )
    _format([file])


def generate_smoke_tests(document, need_tags=False):
    name = generate_api_client_name(document)
    for route, item in document["paths"].items():
        for method, operation in _operations(item):
            tags = operation.get("tags")
            if not tags:
                raise ValueError(
                    f"An OpenAPI tag is required for {method.upper()} {route}"
                )
            tag = tags[0].lower()
            directory = Path("tests")
            if need_tags:
                if Path(tag).name != tag or tag in {".", ".."} or "\\" in tag:
                    raise ValueError(f"Tag cannot be used as a directory name: {tag!r}")
                directory /= tag
            function = f"{method}_{generate_method_name(route)}"
            file = directory / f"test_{function}.py"
            class_name = _pascal(route.removeprefix("/").split("/"))
            source = f"""import allure
import pytest
import requests

from emerald2.common_checkers import api_checkers as check
from framework.data.entities.system_entities.handlers_info.{name}_handlers_info import {function}


@allure.feature({f"{method.upper()} {route}"!r})
class Test{class_name}:
    @pytest.mark.skip
    @pytest.mark.smoke
    @pytest.mark.parametrize("store, request_model, headers",
                             [("your target host", "your request model", "headers")])
    @allure.title({f"[AUTOMATED_ONLY][API] Smoke test for {method.upper()} {route}"!r})
    def test_{function}_success_response(self, {name}_api_client, store, request_model, headers):
        response = {name}_api_client.{function}(headers=headers, data=request_model)
        check.check_status_code(response=response, expected_status_code=requests.codes.ok)
        check.check_json_schema(response=response, schema={function}.response_model_200)
"""
            if _write(file, source, preserve=True):
                _format([file])
