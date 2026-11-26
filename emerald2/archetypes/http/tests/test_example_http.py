from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from emerald2.common_checkers.api_checkers import check_status_code, check_value_in_response
from emerald2.http_api.base_http_api_client import BaseHttpApiClient


class HealthHandler(BaseHTTPRequestHandler):
    """Serve a local response for the example test."""

    def do_GET(self) -> None:
        """Return a JSON health response."""
        body = b'{"status":"ok"}'
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_guest_health() -> None:
    """Check the local server using the guest HTTP session."""
    with ThreadingHTTPServer(('127.0.0.1', 0), HealthHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        client = BaseHttpApiClient(f'http://127.0.0.1:{server.server_port}')
        try:
            response = client.get('/health', to_json=False, use_guest_session=True)
            check_status_code(response, 200)
            check_value_in_response(response, 'ok', '/status')
        finally:
            client.close()
            server.shutdown()
            worker.join()


@pytest.mark.stand
@pytest.mark.skip(reason='Configure the stand and the login endpoint before enabling')
def test_authenticated_example(authenticated_api_client: BaseHttpApiClient) -> None:
    """Check an endpoint requiring a configured login."""
    response = authenticated_api_client.get('/profile', to_json=False)
    check_status_code(response, 200)
