class QueryMixin:
    def find_element(self, locator):
        return self._ensure_locator(locator, first=True)

    def find_all_elements(self, locator):
        return self._ensure_locator(locator).all()

    def find_element_and_get_text(self, locator):
        return self.find_element(locator).inner_text()
