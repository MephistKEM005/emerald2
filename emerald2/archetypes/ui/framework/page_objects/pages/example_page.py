from emerald2.web_ui.base_page import BasePage


class ExamplePage(BasePage):
    input = "#name"
    button = "button"
    status = "#status"

    def enter_name(self, value):
        self.find_element_and_send_keys(self.input, value)
        return self.find_element_and_click(self.button)
