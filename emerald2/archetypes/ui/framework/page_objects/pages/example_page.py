from typing import Self

from emerald2.web_ui.base_page import BasePage
from emerald2.web_ui.components import Button, Input, Text


class ExamplePage(BasePage):
    """Page object for the localized scaffold example."""

    def __init__(self):
        super().__init__()
        self.name = Input(self, '#name', 'Name')
        self.save = Button(
            self,
            {
                'en': self.page.get_by_role('button', name='Save', exact=True),
                'ru': self.page.get_by_role('button', name='Сохранить', exact=True),
            },
            'Save name',
        )
        self.status = Text(self, '#status', 'Saved name')

    def enter_name(self, value: str) -> Self:
        """Fill the input and save the name."""
        self.name.fill(value)
        self.save.click()
        return self
