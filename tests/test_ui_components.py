from unittest.mock import Mock

import pytest
from playwright.sync_api import Locator, Page

from emerald2.web_ui.base_page import BasePage
from emerald2.web_ui.components import BaseComponent, Button, Checkbox, Dropdown, Input
from emerald2.web_ui.mixins import (
    InteractionMixin,
    NavigationMixin,
    QueryMixin,
    WaitMixin,
)


def test_locale_locator_resolution_and_instance_override(monkeypatch):
    browser_page = Mock(spec=Page)
    russian = Mock(spec=Locator)
    monkeypatch.setattr(BasePage, "locale", None)
    BasePage.set_locale("ru")
    default_page = BasePage(browser_page)
    english_page = BasePage(browser_page, locale="en")
    selectors = {"ru": russian, "en": "#save"}
    assert Button(default_page, selectors, "Save").click().get_locator() is russian
    russian.click.assert_called_once()
    assert (
        Button(english_page, selectors, "Save")() is browser_page.locator.return_value
    )
    browser_page.locator.assert_called_once_with("#save")

    with pytest.raises(ValueError, match="no locator for locale 'en'"):
        BaseComponent(english_page, {"ru": russian}, "Save").get_locator()


def test_components_and_existing_page_methods_delegate_to_playwright():
    browser_page = Mock(spec=Page)
    page = BasePage(browser_page)
    assert isinstance(page, (InteractionMixin, NavigationMixin, QueryMixin, WaitMixin))
    locator = browser_page.locator.return_value
    assert page.find_element_and_click("#save") is page
    locator.first.click.assert_called_once()
    assert page.wait_element_to_be_visible("#save") is locator.first
    field = Input(page, locator, "Name")
    assert field.fill("test").clear() is field
    locator.fill.assert_any_call("test")
    locator.fill.assert_called_with("")
    Checkbox(page, locator, "Opt in").check()
    locator.set_checked.assert_called_once_with(True)
    Dropdown(page, locator, "Choice").select_option(label="A")
    locator.select_option.assert_called_once_with(label="A")
