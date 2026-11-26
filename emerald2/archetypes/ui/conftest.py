import pytest
from playwright.sync_api import sync_playwright

import config
from emerald2.common_helpers.attachments import attach_failure_screenshot
from emerald2.fixtures.common_fixtures import environment_url
from emerald2.web_ui.base_page import BasePage
from emerald2.web_ui.page_manager import PageManager

pytest_plugins = ["emerald2.fixtures.common_fixtures"]


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture(scope="session")
def host(environment):
    return environment_url(config.BASE_URLS, environment)


@pytest.fixture
def locale(request):
    return getattr(request, "param", config.DEFAULT_LOCALE)


@pytest.fixture
def page(browser, request, environment, locale, monkeypatch):
    context = browser.new_context()
    try:
        page = context.new_page()
        BasePage.set_env(environment)
        BasePage.set_host(config.BASE_URLS.get(environment, ""))
        monkeypatch.setattr(BasePage, "locale", locale)
        PageManager().set_page(page)
        try:
            yield page
        finally:
            attach_failure_screenshot(request, page)
    finally:
        PageManager().clear()
        context.close()
