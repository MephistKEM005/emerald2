import allure

from .base_component import BaseComponent


class Checkbox(BaseComponent):
    def set_checked(self, checked, **options):
        with allure.step(f"Set {self.name_component} checked={checked}"):
            self.get_locator().set_checked(checked, **options)
            self._wait_loaded()
        return self

    def check(self, **options):
        return self.set_checked(True, **options)

    def uncheck(self, **options):
        return self.set_checked(False, **options)

    def is_checked(self, **options):
        return self.get_locator().is_checked(**options)
