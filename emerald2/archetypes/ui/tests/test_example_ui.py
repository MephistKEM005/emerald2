from emerald2.common_checkers.web_checkers import CommonCheckers
from framework.page_objects.pages.example_page import ExamplePage


def test_example_page(page):
    page.set_content("""
        <label for="name">Name</label><input id="name">
        <button onclick="document.querySelector('#status').textContent =
                         document.querySelector('#name').value">Save</button>
        <p id="status"></p>
    """)
    example = ExamplePage().enter_name("Emerald")
    CommonCheckers.check_element_have_text(example.status, "Emerald", example)
