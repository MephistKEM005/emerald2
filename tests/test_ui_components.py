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


def test_extended_components_resolve_localized_selectors():
    from emerald2.web_ui.components import (
        File,
        Iframe,
        Link,
        Radiobutton,
        Table,
        Textarea,
    )

    raw_page = Mock(spec=Page)
    page = BasePage(raw_page, locale="ru")
    selectors = {"en": "#english", "ru": "#russian"}
    locator = raw_page.locator.return_value

    File(page, selectors, "Upload").set_input_files("test.txt")
    locator.set_input_files.assert_called_once_with(
        "test.txt", timeout=None, no_wait_after=None
    )
    frame = Iframe(page, selectors, "Frame")
    assert frame.content_frame() is locator.content_frame
    assert frame.frame_locator("iframe") is locator.frame_locator.return_value
    table = Table(page, selectors, "Table")
    assert table.rows() is locator.get_by_role.return_value
    locator.get_by_role.assert_called_with("row")
    Textarea(page, selectors, "Notes").fill("first\nsecond")
    locator.fill.assert_called_once_with("first\nsecond")
    Radiobutton(page, selectors, "Choice").check()
    locator.set_checked.assert_called_once_with(True)

    link = Link(page, selectors, "Next", BasePage, {"path": "/next"})
    destination = link.click()
    assert destination.page is raw_page
    assert destination.locale == "ru"
    assert destination.path == "/next"
    assert all(call.args == ("#russian",) for call in raw_page.locator.call_args_list)


def test_tab_switch_updates_page_object_and_current_page():
    from emerald2.web_ui.page_manager import PageManager

    first, second = Mock(spec=Page), Mock(spec=Page)
    first.context.pages = second.context.pages = [first, second]
    page = BasePage(first, locale="en")
    try:
        assert page.switch_browser_tab() is page
        assert page.page is second
        assert BasePage().page is second
        second.bring_to_front.assert_called_once()
        page.switch_browser_tab(0)
        assert page.page is first
        assert page.locale == "en"
    finally:
        PageManager().clear()


def test_navigation_waits_for_readiness_after_click():
    raw_page = Mock(spec=Page)
    page = BasePage(raw_page)
    page.locator_to_open = "#open"
    page.locator_to_wait = ["#heading", "#form"]

    assert page.open_page_by_locator() is page
    assert [call.args for call in raw_page.locator.call_args_list] == [
        ("#open",),
        ("#heading",),
        ("#form",),
    ]
    element = raw_page.locator.return_value.first
    element.click.assert_called_once()
    assert element.wait_for.call_count == 2


def test_offset_drag_releases_mouse_after_move_failure():
    raw_page = Mock(spec=Page)
    page = BasePage(raw_page)
    raw_page.locator.return_value.first.bounding_box.return_value = {
        "x": 0,
        "y": 0,
        "width": 10,
        "height": 10,
    }
    raw_page.mouse.move.side_effect = [None, RuntimeError("Drag interrupted")]

    with pytest.raises(RuntimeError, match="Drag interrupted"):
        page.drag_and_drop("#item", x=10, wait_for_load=False)
    raw_page.mouse.up.assert_called_once()
