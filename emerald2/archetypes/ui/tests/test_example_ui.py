import pytest
from emerald2.common_checkers.web_checkers import CommonCheckers
from playwright.sync_api import Page

from framework.page_objects.pages.example_page import ExamplePage


@pytest.mark.parametrize('locale', ['en', 'ru'], indirect=True)
def test_example_page(page: Page, locale: str) -> None:
    """Choose and click the button for the current locale."""
    button_label = {'en': 'Save', 'ru': 'Сохранить'}[locale]
    page.set_content(f"""
        <label for="name">Name</label><input id="name">
        <button onclick="document.querySelector('#status').textContent =
                         document.querySelector('#name').value">{button_label}</button>
        <p id="status"></p>
    """)
    example = ExamplePage().enter_name('Emerald')
    CommonCheckers.check_element_have_text(example.status(), 'Emerald', example)
