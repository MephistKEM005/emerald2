from ..settings import DEFAULT_WAIT


class InteractionMixin:
    def find_element_and_click(self, locator, timeout=DEFAULT_WAIT):
        self.find_element(locator).click(timeout=timeout)
        return self

    def find_element_and_send_keys(self, locator, data):
        self.find_element(locator).fill(data)
        return self
