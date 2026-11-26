from urllib.parse import urlsplit

import allure

from ..page_manager import PageManager
from ..settings import DEFAULT_WAIT


class NavigationMixin:
    def open_page_by_url(self, url=None):
        if url is None:
            if not self.host:
                raise ValueError("Set the base page host first")
            url = self.host.rstrip("/") + (
                "/" + self.path.lstrip("/") if self.path else ""
            )
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Expected an absolute HTTP(S) URL")
        self.page.goto(url)
        return self

    def refresh_page(self, timeout=DEFAULT_WAIT):
        self.page.reload(wait_until="domcontentloaded", timeout=timeout)
        return self

    def return_to_previous_page(self):
        self.page.go_back()
        return self

    @allure.step("Open page by clicking an element")
    def open_page_by_locator(
        self, locator=None, locator_to_wait=None, locator_to_move_to=None
    ):
        opening = self.locator_to_open if locator is None else locator
        scroll_target = (
            self.locator_to_move_to
            if locator_to_move_to is None
            else locator_to_move_to
        )
        if scroll_target is not None:
            self.find_element(scroll_target).scroll_into_view_if_needed(
                timeout=DEFAULT_WAIT
            )
        if opening is not None:
            self.find_element_and_click(opening)
        elif scroll_target is None:
            raise ValueError("Set locator_to_open or locator_to_move_to for the page")
        return self.wait_page_loaded(locator_to_wait)

    @allure.step("Switch browser tab")
    def switch_browser_tab(self, index=None):
        """Select a tab by zero-based index, or the first other tab."""
        pages = self.page.context.pages
        if index is None:
            target = next((page for page in pages if page != self.page), self.page)
        else:
            target = pages[index]
        target.bring_to_front()
        self._page = target
        PageManager().set_page(target)
        return self
