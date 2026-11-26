from collections.abc import Iterator

import pytest
from emerald2.common_helpers.secrets import get_secret
from emerald2.http_api.base_http_api_client import BaseHttpApiClient
from requests import Response

import config


def build_login_data(username: str, password: str) -> dict[str, str]:
    """Adapt these field names to the tested API."""
    return {'username': username, 'password': password}


def apply_login_result(client: BaseHttpApiClient, response: Response) -> None:
    """Set a bearer token if returned; cookies in the response are retained."""
    if response.content and 'json' in response.headers.get('Content-Type', ''):
        payload = response.json()
        token = payload.get('access_token') if isinstance(payload, dict) else None
        if token:
            client.session.headers['Authorization'] = f'Bearer {token}'
            return
    if not client.session.cookies:
        raise ValueError('The login response contained neither an access token nor a session cookie')


@pytest.fixture
def authenticated_api_client(service_url: str, environment: str) -> Iterator[BaseHttpApiClient]:
    """Create an API client authenticated against the configured stand."""
    endpoint = config.LOGIN_ENDPOINTS.get(environment, {})
    if not endpoint.get('path'):
        raise ValueError(f"Set LOGIN_ENDPOINTS[{environment!r}]['path'] in config.py")
    prefix = environment.upper()
    client = BaseHttpApiClient(service_url)
    try:
        response = client.request(
            endpoint.get('method', 'POST'),
            endpoint['path'],
            data=build_login_data(get_secret(f'{prefix}_API_USERNAME'), get_secret(f'{prefix}_API_PASSWORD')),
            need_allure_log=False,
            check_status=endpoint.get('expected_status', 200),
        )
        apply_login_result(client, response)
        yield client
    finally:
        client.close()
