from collections.abc import Mapping

import allure
from playwright.sync_api import Locator, expect


class BaseComponent:
    def __init__(self, page, locator, name_component, locator_to_wait=None):
        self.base_page = page
        self.locator = locator
        self.name_component = name_component
        self.locator_to_wait = locator_to_wait

    def get_locator(self) -> Locator:
        """Resolve a selector or a mapping keyed by the page locale."""
        locator = self.locator
        if isinstance(locator, Mapping):
            locale = self.base_page.locale
            key = getattr(locale, "value", locale)
            if key not in locator:
                choices = ", ".join(str(choice) for choice in locator)
                raise ValueError(
                    f"{self.name_component}: no locator for locale {key!r}; available: {choices}"
                )
            locator = locator[key]
        return self.base_page._ensure_locator(locator)

    def __call__(self) -> Locator:
        return self.get_locator()

    def _wait_loaded(self):
        if self.locator_to_wait is not None:
            expect(self.base_page._ensure_locator(self.locator_to_wait)).to_be_visible()

    def click(self, **options):
        with allure.step(f"Click {self.name_component}"):
            self.get_locator().click(**options)
            self._wait_loaded()
        return self

    def inner_text(self, **options):
        return self.get_locator().inner_text(**options)

    def count(self):
        return self.get_locator().count()

    def is_visible(self):
        return self.get_locator().is_visible()
