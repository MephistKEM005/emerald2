import allure
from jsonschema import validate
from requests import Response

from emerald2.common_helpers.base_helper import get_value


def _payload(response):
    return response.json() if isinstance(response, Response) else response


@allure.step("Check HTTP status")
def check_status_code(response, expected_status_code):
    assert response.status_code == expected_status_code, (
        f"Expected HTTP {expected_status_code}, got {response.status_code}"
    )


@allure.step("Validate response JSON schema")
def check_json_schema(response, schema):
    validate(
        _payload(response),
        schema if isinstance(schema, dict) else schema.model_json_schema(),
    )


@allure.step("Check response error message")
def check_error_message(response, expected_error_message, path_to_actual_error_message):
    actual = get_value(_payload(response), path_to_actual_error_message)
    assert actual == expected_error_message, (
        f"Expected {expected_error_message!r}, got {actual!r}"
    )


@allure.step("Check value in response")
def check_value_in_response(response, expected_value, path_to_value):
    actual = get_value(_payload(response), path_to_value)
    assert actual == expected_value, f"Expected {expected_value!r}, got {actual!r}"
