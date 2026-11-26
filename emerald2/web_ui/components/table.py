from .base_component import BaseComponent


class Table(BaseComponent):
    """A table scoped to its own root locator."""

    def rows(self):
        return self.get_locator().get_by_role("row")

    def cells(self):
        return self.get_locator().get_by_role("cell")
