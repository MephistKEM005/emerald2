import allure
from playwright.sync_api import expect

from ..settings import DEFAULT_WAIT


class WaitMixin:
    def wait_element_to_be_visible(self, locator, timeout=DEFAULT_WAIT):
        element = self.find_element(locator)
        element.wait_for(state="visible", timeout=timeout)
        return element

    def wait_element_to_disappear(self, locator, timeout=DEFAULT_WAIT):
        self.find_element(locator).wait_for(state="hidden", timeout=timeout)
        return self

    def wait_page_loaded(self, locator_to_wait=None):
        """Wait for all supplied readiness locators, if configured."""
        locators = self.locator_to_wait if locator_to_wait is None else locator_to_wait
        if locators is None:
            return self
        if not isinstance(locators, (list, tuple)):
            locators = [locators]
        for locator in locators:
            self.wait_element_to_be_visible(locator)
        return self

    @allure.step("Wait for the expected URL")
    def wait_url_changes(self, url_to_verify, timeout=DEFAULT_WAIT):
        """Return whether the page reached the expected URL before the timeout."""
        try:
            expect(self.page).to_have_url(url_to_verify, timeout=timeout)
        except AssertionError:
            return False
        return True
