from .button import Button


class Link(Button):
    """Clickable link that can return the destination Page Object."""

    def __init__(
        self,
        page,
        locator,
        name_component,
        opens_page=None,
        param_to_init_page=None,
        locator_to_wait=None,
    ):
        super().__init__(page, locator, name_component, locator_to_wait)
        self.opens_page = opens_page
        self.param_to_init_page = dict(param_to_init_page or {})

    def click(self, opens_page=None, **options):
        super().click(**options)
        destination = opens_page or self.opens_page
        if destination is None or options.get("trial"):
            return self
        params = {
            "page": self.base_page.page,
            "locale": self.base_page.locale,
            **self.param_to_init_page,
        }
        return destination(**params)
