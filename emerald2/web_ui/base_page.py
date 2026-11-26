from .mixins import (
    InteractionMixin,
    MockMixin,
    NavigationMixin,
    QueryMixin,
    ScreenshotMixin,
    StorageMixin,
    WaitMixin,
)
from .page_manager import PageManager
from .settings import DEFAULT_WAIT

__all__ = ["DEFAULT_WAIT", "BasePage"]


class BasePage(
    NavigationMixin,
    WaitMixin,
    InteractionMixin,
    QueryMixin,
    StorageMixin,
    ScreenshotMixin,
    MockMixin,
):
    environment = None
    host = ""
    locale = None
    locator_to_open = None
    locator_to_wait = None
    locator_to_move_to = None

    def __init__(self, page=None, path="", *, locale=None):
        self._page = PageManager().get_page() if page is None else page
        self.path = path
        if locale is not None:
            self.locale = locale

    @classmethod
    def set_env(cls, env):
        cls.environment = env

    @classmethod
    def set_host(cls, host):
        cls.host = host

    @classmethod
    def set_locale(cls, locale):
        """Set the default UI locale for pages without an instance override."""
        cls.locale = locale

    @property
    def page(self):
        return self._page

    @property
    def current_url(self):
        return self.page.url

    def _ensure_locator(self, locator, first=False):
        resolved = self.page.locator(locator) if isinstance(locator, str) else locator
        return resolved.first if first else resolved
