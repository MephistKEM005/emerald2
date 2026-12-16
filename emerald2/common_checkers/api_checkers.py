import allure
from jsonschema import ValidationError, validate
from requests import Response

from emerald2.common_helpers.base_helper import get_value
from emerald2.http_api.log_to_allure import attach_details
from emerald2.reporting.redaction import redaction


def _payload(response):
    return response.json() if isinstance(response, Response) else response


def check_status_code(response, expected_status_code):
    with allure.step("Check HTTP status"):
        actual = response.status_code
        attach_details(
            "HTTP status",
            {"expected": redaction.value(expected_status_code), "actual": actual},
        )
        if actual != expected_status_code:
            message = f"Expected HTTP {expected_status_code}, got {actual}"
            raise AssertionError(redaction.text(message))


def check_json_schema(response, schema):
    with allure.step("Validate response JSON schema"):
        payload = _payload(response)
        redaction.learn(payload)
        try:
            validate(
                payload,
                schema if isinstance(schema, dict) else schema.model_json_schema(),
            )
        except ValidationError as error:
            path = tuple(map(str, error.absolute_path))
            safe_path = tuple(redaction.value(part) for part in error.absolute_path)
            schema_path = tuple(
                redaction.value(part) for part in error.absolute_schema_path
            )
            rule = redaction.value(error.validator)
            location = "/" + "/".join(map(str, safe_path)) if safe_path else "(root)"
            constraint_path = path if rule in {"const", "enum", "pattern"} else ()
            expected = redaction.value(error.validator_value, constraint_path)
            actual = redaction.value(error.instance, path)
            attach_details(
                "JSON schema mismatch",
                {
                    "path": location,
                    "rule": rule,
                    "expected": expected,
                    "actual": actual,
                },
            )
            raise ValidationError(
                f"JSON schema mismatch at {location!r} (rule {rule!r})",
                validator=rule,
                validator_value=expected,
                instance=actual,
                path=safe_path,
                schema_path=schema_path,
            ) from None


def check_error_message(response, expected_error_message, path_to_actual_error_message):
    with allure.step("Check response error message"):
        _check_value(response, expected_error_message, path_to_actual_error_message)


def check_value_in_response(response, expected_value, path_to_value):
    with allure.step("Check value in response"):
        _check_value(response, expected_value, path_to_value)


def _check_value(response, expected, path):
    payload = _payload(response)
    redaction.learn(payload)
    try:
        actual = get_value(payload, path)
    except AssertionError as error:
        raise AssertionError(redaction.text(str(error))) from None

    segments = tuple(path[1:].split("/"))
    location = redaction.text(path)
    matches = actual == expected
    safe_expected = redaction.value(expected, segments)
    safe_actual = redaction.value(actual, segments)
    attach_details(
        "Value comparison",
        {"path": location, "expected": safe_expected, "actual": safe_actual},
    )
    if not matches:
        if safe_actual == safe_expected:
            raise AssertionError(f"Values differ at {location!r}")
        raise AssertionError(
            f"At {location!r}: expected {safe_expected!r}, got {safe_actual!r}"
        )
