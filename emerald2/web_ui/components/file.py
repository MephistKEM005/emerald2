import allure

from .input import Input


class File(Input):
    """File input accepting paths and Playwright file payloads."""

    def set_input_files(self, files, timeout=None, no_wait_after=None):
        with allure.step(f"Set files for {self.name_component}"):
            self.get_locator().set_input_files(
                files, timeout=timeout, no_wait_after=no_wait_after
            )
            self._wait_loaded()
        return self
