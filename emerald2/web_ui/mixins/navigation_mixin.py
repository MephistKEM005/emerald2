from urllib.parse import urlsplit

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
