import json
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import allure

from emerald2.reporting.redaction import SENSITIVE as SENSITIVE  # noqa: PLC0414
from emerald2.reporting.redaction import is_sensitive as is_sensitive  # noqa: PLC0414
from emerald2.reporting.redaction import redaction


def mask_sensitive_data(data, mask="***"):
    return redaction.value(data, mask=mask)


def mask_sensitive_data_in_headers(headers, mask="***"):
    return mask_sensitive_data(dict(headers), mask)


def _body_summary(body, content_type):
    if body is None:
        return None
    if "multipart/" in content_type or not isinstance(body, (str, bytes)):
        return "<multipart or streamed body>"
    if len(body) > 65_536:
        return f"<body omitted, {len(body)} bytes or characters>"
    if "application/x-www-form-urlencoded" in content_type:
        return [
            (redaction.text(key), redaction.value(value, (key,)))
            for key, value in parse_qsl(
                body.decode() if isinstance(body, bytes) else body
            )
        ]
    try:
        return mask_sensitive_data(json.loads(body))
    except (ValueError, TypeError):
        return "<non-JSON body omitted>"


def _safe_url(url):
    parts = urlsplit(url)
    query = [
        (redaction.text(key), redaction.value(value, (key,)))
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
    ]
    return redaction.text(
        urlunsplit(
            parts._replace(
                netloc=parts.netloc.rsplit("@", 1)[-1], query=urlencode(query)
            )
        )
    )


def request_details(request):
    details = {
        "method": request.method,
        "url": _safe_url(request.url),
        "headers": mask_sensitive_data_in_headers(request.headers),
        "body": _body_summary(request.body, request.headers.get("Content-Type", "")),
    }
    return redaction.value(details)


def response_details(response):
    details = {
        "status": response.status_code,
        "headers": mask_sensitive_data_in_headers(response.headers),
        "body": _body_summary(
            response.content, response.headers.get("Content-Type", "")
        ),
    }
    return redaction.value(details)


def attach_details(name, details):
    allure.attach(
        json.dumps(details, ensure_ascii=False, indent=2),
        name,
        allure.attachment_type.JSON,
    )


def attach_request(request):
    attach_details("HTTP request", request_details(request))


def attach_response(response):
    attach_details("HTTP response", response_details(response))
