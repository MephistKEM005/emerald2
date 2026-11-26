from pathlib import Path

import allure
import pytest
from PIL import Image, ImageChops

from emerald2.utilities.screenshot import Screenshot


class ScreenshotCheckers:
    @staticmethod
    @allure.step("Compare screenshots")
    def check_screenshots_are_equal(
        temp_screenshot,
        project_screenshot,
        gif_duration_in_ms=200,
        diff_tolerance=5.0,
        image_size=None,
    ):
        merged = None
        try:
            with (
                Image.open(project_screenshot.path) as expected,
                Image.open(temp_screenshot.path) as actual,
            ):
                size = image_size or expected.size
                if actual.size != size:
                    actual = actual.resize(size)
                    actual.save(temp_screenshot.path)
                if expected.size != size:
                    expected = expected.resize(size)
                merged = ImageChops.add_modulo(expected, actual)
                difference = ImageChops.difference(expected, actual).convert("1")
                ratio = 1 - difference.histogram()[0] / (size[0] * size[1])
                assert ratio < diff_tolerance / 100, (
                    f"Images differ by {ratio * 100:.1f}%, allowed below {diff_tolerance}%"
                )
        except (AssertionError, ValueError) as error:
            actual_path = temp_screenshot.path
            expected_path = project_screenshot.path
            folder = Path(temp_screenshot.folder)
            allure.attach.file(
                actual_path, "actual_screenshot.png", allure.attachment_type.PNG
            )
            if merged is not None:
                expected_path = folder / f"diff_{project_screenshot.name}"
                merged.convert("RGB").save(expected_path)
            allure.attach.file(
                str(expected_path), "project_screenshot.png", allure.attachment_type.PNG
            )
            name = project_screenshot.name_for_gif
            Screenshot.create_gif(
                name, [project_screenshot, temp_screenshot], folder, gif_duration_in_ms
            )
            allure.attach.file(str(folder / name), name, allure.attachment_type.GIF)
            pytest.fail(str(error))
