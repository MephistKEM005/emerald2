# emerald2 ui test project

Install with `python -m pip install -r requirements.txt`.
Run the local examples with `python -m pytest -n 2 --alluredir allure-results`.
Configure the URLs in `config.py` before writing tests using the environment
fixtures. Select the stand with `--environment test` or `--environment preprod`.

The GitHub Actions workflow runs internal pull requests against `test`.
Set repository variables `ALLURE_SERVER_URL` and `ALLURE_PROJECT_ID`
to publish to an existing Allure Docker Service project. Store
`ALLURE_USERNAME`, `ALLURE_PASSWORD`, `TELEGRAM_BOT_TOKEN`, and
`TELEGRAM_CHAT_ID` in GitHub Secrets as needed. Local secrets can go
in the ignored `.env`, using `.env.example` as a reference.
Open downloaded results with `allure serve allure-results`.

Install Chromium first with `python -m playwright install chromium`.
Use `--with-deps` as well on Ubuntu if browser system libraries are missing.

## Localized components

`BasePage` composes navigation, query, wait, interaction, storage,
screenshot and mock mixins. Existing page methods remain available.
`Button`, `Input`, `Text`, `Checkbox` and `Dropdown` accept a selector,
a Playwright locator, or a mapping from locale to selector or locator.

The browser page fixture sets the UI context locale from `DEFAULT_LOCALE`
in `config.py`. Override it per test using indirect pytest parametrization:

```python
@pytest.mark.parametrize("locale", ["en", "ru"], indirect=True)
def test_example(page, locale):
    ...
```

The locale selects component locators. Configure the website language in
your project separately, for example through the URL, cookies, or the
application's language switch.
