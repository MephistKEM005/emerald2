from urllib.parse import urlsplit

from .page_manager import PageManager

DEFAULT_WAIT = 10_000


class BasePage:
    environment = None
    host = ""

    def __init__(self, page=None, path=""):
        self._page = PageManager().get_page() if page is None else page
        self.path = path

    @classmethod
    def set_env(cls, env):
        cls.environment = env

    @classmethod
    def set_host(cls, host):
        cls.host = host

    @property
    def page(self):
        return self._page

    @property
    def current_url(self):
        return self.page.url

    def _ensure_locator(self, locator, first=False):
        resolved = self.page.locator(locator) if isinstance(locator, str) else locator
        return resolved.first if first else resolved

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

    def find_element(self, locator):
        return self._ensure_locator(locator, first=True)

    def find_all_elements(self, locator):
        return self._ensure_locator(locator).all()

    def wait_element_to_be_visible(self, locator, timeout=DEFAULT_WAIT):
        element = self.find_element(locator)
        element.wait_for(state="visible", timeout=timeout)
        return element

    def wait_element_to_disappear(self, locator, timeout=DEFAULT_WAIT):
        self.find_element(locator).wait_for(state="hidden", timeout=timeout)
        return self

    def find_element_and_click(self, locator, timeout=DEFAULT_WAIT):
        self.find_element(locator).click(timeout=timeout)
        return self

    def find_element_and_send_keys(self, locator, data):
        self.find_element(locator).fill(data)
        return self
