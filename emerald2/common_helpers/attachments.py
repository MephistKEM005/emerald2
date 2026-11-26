import warnings

import allure
from playwright.sync_api import Error


def attach_failure_screenshot(request, page):
    if any(
        getattr(getattr(request.node, f"rep_{phase}", None), "failed", False)
        for phase in ("setup", "call")
    ):
        try:
            allure.attach(
                page.screenshot(), "Failure screenshot", allure.attachment_type.PNG
            )
        except Error:
            warnings.warn("Could not attach the browser screenshot", stacklevel=2)
