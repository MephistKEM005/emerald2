import re

import allure
from playwright.sync_api import expect

from emerald2.web_ui.base_page import DEFAULT_WAIT


def _locator(locator, page, first=True):
    if isinstance(locator, str):
        if page is None:
            raise ValueError("A page is required for a string selector")
        return page._ensure_locator(locator, first=first)
    return locator


class CommonCheckers:
    @staticmethod
    @allure.step("Check that the element contains text")
    def check_element_contains_text(
        locator, expected_text, page=None, timeout=DEFAULT_WAIT
    ):
        expect(_locator(locator, page)).to_contain_text(expected_text, timeout=timeout)

    @staticmethod
    @allure.step("Check the element text")
    def check_element_have_text(locator, expected_text, page, timeout=DEFAULT_WAIT):
        expect(_locator(locator, page)).to_have_text(expected_text, timeout=timeout)

    @staticmethod
    @allure.step("Check the field value")
    def check_locator_have_value(locator, expected_text, page, timeout=DEFAULT_WAIT):
        expect(_locator(locator, page)).to_have_value(expected_text, timeout=timeout)

    @staticmethod
    @allure.step("Check the element attribute")
    def check_element_have_attribute(locator, attr, val):
        expect(locator).to_have_attribute(attr, val)

    @staticmethod
    @allure.step("Check the number of matching elements")
    def check_quantity_elements_on_page(locator, count, page, timeout=DEFAULT_WAIT):
        expect(_locator(locator, page, first=False)).to_have_count(
            count, timeout=timeout
        )

    @staticmethod
    @allure.step("Check that the element is visible")
    def check_element_is_visible(element_or_locator, page, timeout=DEFAULT_WAIT):
        expect(_locator(element_or_locator, page)).to_be_visible(timeout=timeout)

    @staticmethod
    @allure.step("Check that the element is hidden")
    def check_element_is_not_visible(locator, page, timeout=DEFAULT_WAIT):
        expect(_locator(locator, page)).to_be_hidden(timeout=timeout)

    @staticmethod
    @allure.step("Check that the element is enabled")
    def check_element_is_enabled(locator, page):
        expect(_locator(locator, page)).to_be_enabled()

    @staticmethod
    @allure.step("Check that the element is disabled")
    def check_element_is_disabled(locator, page, timeout=DEFAULT_WAIT):
        expect(_locator(locator, page)).to_be_disabled(timeout=timeout)

    @staticmethod
    @allure.step("Check the current URL")
    def check_url_contains_substring(page, url_to_verify=None):
        expected = (
            page.host.rstrip("/") + "/" + page.path.lstrip("/")
            if url_to_verify is None
            else url_to_verify
        )
        expect(page.page).to_have_url(re.compile(re.escape(expected)))
