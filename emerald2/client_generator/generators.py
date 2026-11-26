import subprocess
import sys

import requests

from emerald2.common_actions import find_and_import_config

from .gen_logic import (
    MODELS,
    generate_api_client,
    generate_handlers_entities,
    generate_smoke_tests,
)


def health_check_and_generate_swagger_json_url(service_url):
    for version in ("v3", "v2", "v1"):
        url = f"{service_url.rstrip('/')}/swagger/{version}/swagger.json"
        try:
            with requests.get(url, timeout=10) as response:
                if response.status_code == 200:
                    return url
        except requests.RequestException:
            continue
    return url


def _document(url):
    with requests.get(url, timeout=20) as response:
        response.raise_for_status()
        document = response.json()
    if not isinstance(document, dict) or not {"info", "paths"} <= document.keys():
        raise ValueError(f"Invalid Swagger document at {url}")
    return document


def _targets(config):
    services = getattr(config, "TARGET_SERVICE", {})
    if not services:
        raise ValueError("TARGET_SERVICE must contain at least one service")
    return services


def _named_service(config, name):
    try:
        return config.SERVICES[name]
    except (AttributeError, KeyError) as error:
        raise ValueError(f"Unknown service: {name}") from error


def generate_clients(service_name=None, service_url=None):
    config = find_and_import_config()
    if service_name:
        urls = [_named_service(config, service_name)]
    elif service_url:
        urls = [service_url]
    else:
        urls = _targets(config).values()
    for url in urls:
        generate_api_client(_document(health_check_and_generate_swagger_json_url(url)))


def generate_models(service_name=None):
    config = find_and_import_config()
    if service_name:
        url = health_check_and_generate_swagger_json_url(
            _named_service(config, service_name)
        )
    else:
        for target_name, service_url in _targets(config).items():
            service_name = target_name
            url = health_check_and_generate_swagger_json_url(service_url)
            generate_handlers_entities(_document(url))
    name = service_name.replace("-", "_")
    folder = MODELS / f"{name}_models"
    folder.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "datamodel_code_generator",
        "--url",
        url,
        "--snake-case-field",
        "--output-model-type",
        "pydantic_v2.BaseModel",
        "--allow-extra-fields",
        "--allow-private-network",
        "--output",
    ]
    result = subprocess.run(
        [*command, str(folder / f"{name}_model.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    if (
        result.returncode
        and "Modular references require an output directory" in result.stderr
    ):
        result = subprocess.run(
            [*command, str(folder)], capture_output=True, text=True, check=False
        )
    if result.returncode:
        raise ValueError(
            f"Model generation failed for {service_name}: {result.stderr.strip()}"
        )


def generate_smokes(need_tags=False):
    config = find_and_import_config()
    service_url = next(iter(_targets(config).values()))
    url = health_check_and_generate_swagger_json_url(service_url)
    generate_smoke_tests(_document(url), need_tags)
