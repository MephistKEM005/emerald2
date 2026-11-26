import allure
from playwright.sync_api import FrameLocator

from .base_component import BaseComponent


class Iframe(BaseComponent):
    """An iframe with access to the document inside it."""

    def content_frame(self) -> FrameLocator:
        with allure.step(f"Enter {self.name_component}"):
            return self.get_locator().content_frame

    def frame_locator(self, selector: str) -> FrameLocator:
        with allure.step(f"Find a frame inside {self.name_component}"):
            return self.get_locator().frame_locator(selector)
