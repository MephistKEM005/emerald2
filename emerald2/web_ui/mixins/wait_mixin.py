from ..settings import DEFAULT_WAIT


class WaitMixin:
    def wait_element_to_be_visible(self, locator, timeout=DEFAULT_WAIT):
        element = self.find_element(locator)
        element.wait_for(state="visible", timeout=timeout)
        return element

    def wait_element_to_disappear(self, locator, timeout=DEFAULT_WAIT):
        self.find_element(locator).wait_for(state="hidden", timeout=timeout)
        return self
