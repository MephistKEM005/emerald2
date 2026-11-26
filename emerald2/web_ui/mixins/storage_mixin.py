class StorageMixin:
    def set_local_storage_data(self, key, value):
        self.page.evaluate(
            "([key, value]) => localStorage.setItem(key, value)", [key, value]
        )
        return self

    def get_local_storage_item(self, item_name):
        return self.page.evaluate("key => localStorage.getItem(key)", item_name)

    def remove_local_storage_item(self, key):
        self.page.evaluate("key => localStorage.removeItem(key)", key)

    def get_cookie(self, name):
        return next(
            (
                cookie
                for cookie in self.page.context.cookies(self.current_url)
                if cookie["name"] == name
            ),
            None,
        )

    def set_cookie(self, name_cookie, value_cookie):
        self.page.context.add_cookies(
            [{"name": name_cookie, "value": value_cookie, "url": self.current_url}]
        )

    def get_text_from_clipboard(self):
        """Read text using the browser Clipboard API."""
        return self.page.evaluate("() => navigator.clipboard.readText()")

    def set_text_to_clipboard(self, text):
        """Write text using the browser Clipboard API."""
        self.page.evaluate("text => navigator.clipboard.writeText(text)", text)
