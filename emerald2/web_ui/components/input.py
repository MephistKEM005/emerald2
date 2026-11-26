import allure

from .base_component import BaseComponent


class Input(BaseComponent):
    def fill(self, value, **options):
        with allure.step(f"Fill {self.name_component}"):
            self.get_locator().fill(value, **options)
            self._wait_loaded()
        return self

    def clear(self, **options):
        return self.fill("", **options)

    def input_value(self, **options):
        return self.get_locator().input_value(**options)
