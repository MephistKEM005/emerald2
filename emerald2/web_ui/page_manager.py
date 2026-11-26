from threading import local


class PageManager:
    _state = local()

    def set_page(self, page):
        self._state.page = page

    def get_page(self):
        page = getattr(self._state, "page", None)
        if page is None:
            raise RuntimeError("No Playwright page is registered")
        return page

    def clear(self):
        self._state.page = None
