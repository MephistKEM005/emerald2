import pytest

import config
from emerald2.fixtures.common_fixtures import environment_url
from emerald2.http_api.base_http_api_client import BaseHttpApiClient

pytest_plugins = [
    "emerald2.fixtures.common_fixtures",
    "framework.data.fixtures.api_fixtures",
    "framework.data.fixtures.auth",
]


@pytest.fixture(scope="session")
def service_url(environment):
    return environment_url(config.BASE_URLS, environment)


@pytest.fixture
def guest_api_client(service_url):
    client = BaseHttpApiClient(service_url)
    try:
        yield client
    finally:
        client.close()
