import allure

from ..settings import DEFAULT_WAIT


class InteractionMixin:
    def find_element_and_click(self, locator, timeout=DEFAULT_WAIT):
        self.find_element(locator).click(timeout=timeout)
        return self

    def find_element_and_send_keys(self, locator, data):
        self.find_element(locator).fill(data)
        return self

    @allure.step("Drag and drop")
    def drag_and_drop(self, locator, x=0, y=0, wait_for_load=True, *, target=None):
        """Drag from the element center by an offset or onto another element."""
        if target is not None and (x or y):
            raise ValueError("Pass either a target or an offset")
        if wait_for_load:
            self.page.wait_for_load_state("networkidle", timeout=DEFAULT_WAIT)
        source = self.find_element(locator)
        if target is not None:
            source.drag_to(self.find_element(target), timeout=DEFAULT_WAIT)
            return
        source.scroll_into_view_if_needed(timeout=DEFAULT_WAIT)
        box = source.bounding_box(timeout=DEFAULT_WAIT)
        if box is None:
            raise ValueError("Cannot drag an element without a visible bounding box")
        start_x = box["x"] + box["width"] / 2
        start_y = box["y"] + box["height"] / 2
        mouse = self.page.mouse
        mouse.move(start_x, start_y)
        mouse.down()
        try:
            mouse.move(start_x + x, start_y + y)
        finally:
            mouse.up()
