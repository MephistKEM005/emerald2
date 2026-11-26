import allure

from .input import Input


class Dropdown(Input):
    def select_option(self, *args, **options):
        with allure.step(f"Select option in {self.name_component}"):
            self.get_locator().select_option(*args, **options)
            self._wait_loaded()
        return self
