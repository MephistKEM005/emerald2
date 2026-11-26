class ScreenshotMixin:
    def screenshot_page_viewport(self, path=None, **options):
        return self.page.screenshot(path=path, **options)

    def get_full_size_screenshot(self, path=None, **options):
        return self.page.screenshot(path=path, full_page=True, **options)

    def screenshot_fragment(self, locator, path=None, **options):
        return self.find_element(locator).screenshot(path=path, **options)
