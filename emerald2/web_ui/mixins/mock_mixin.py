class MockMixin:
    def mock_responses(self, url, **response):
        """Register a Playwright route that responds with the given fulfill options."""
        self.page.route(url, lambda route: route.fulfill(**response))
        return self
