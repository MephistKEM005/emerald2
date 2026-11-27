# emerald2 ui test project

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On PowerShell, activate with `.\.venv\Scripts\Activate.ps1`.
If the scaffold was created with `start --setup` in the active virtual
environment, the requirements have already been installed. The scaffold pins
the public wheel resolved at creation time. Update the wheel URL in
`requirements.txt` and the reporting jobs together when upgrading.

Install Chromium before running UI tests:

```bash
python -m playwright install chromium
```

On Ubuntu, add `--with-deps` if browser system libraries are missing.

## Run tests and view reports

```bash
python -m pytest --environment test -n 2 --alluredir allure-results --clean-alluredir
allure serve allure-results
```

`allure serve` requires the separate Allure CLI. Configure the URLs in
`config.py` before writing tests using the environment fixtures. Select a
stand with `--environment test` or `--environment preprod`.
Run `python -m ruff check .` to lint the project or `python -m ruff format .`
to format it using the included `ruff.toml`.

The GitHub Actions workflow runs internal pull requests against `test`.
Set repository variables `ALLURE_SERVER_URL` and `ALLURE_PROJECT_ID`
to publish to an existing Allure Docker Service project. Store
`ALLURE_USERNAME`, `ALLURE_PASSWORD`, `TELEGRAM_BOT_TOKEN`, and
`TELEGRAM_CHAT_ID` in GitHub Secrets as needed. Local secrets can go
in the ignored `.env`, using `.env.example` as a reference.
Open downloaded results with `allure serve allure-results`.

## Localized components

`BasePage` composes navigation, query, wait, interaction, storage,
screenshot and mock mixins. Existing page methods remain available.
`Button`, `Input`, `Text`, `Checkbox` and `Dropdown` accept a selector,
a Playwright locator, or a mapping from locale to selector or locator.

The browser page fixture sets the UI context locale from `DEFAULT_LOCALE`
in `config.py`. Override it per test using indirect pytest parametrization:

```python
@pytest.mark.parametrize('locale', ['en', 'ru'], indirect=True)
def test_example(page, locale): ...
```

The locale selects component locators. Configure the website language in
your project separately, for example through the URL, cookies, or the
application's language switch.

The component catalog also includes `File` for uploading files, `Iframe`
for locating elements inside a frame, `Table` for rows and cells, and
`Link`, `Textarea`, and `Radiobutton`. All accept the same locale mappings.

Use `open_page_by_locator()` to click and wait for readiness elements.
`switch_browser_tab()` selects the first other open tab, or pass a zero-based
tab index. It also updates the active page used for new Page Objects.
Build a new Page Object in the selected tab if a previous component
stores a Playwright Locator created in another tab.
`wait_url_changes(expected)` returns whether the URL reached the expected
value. Use `drag_and_drop(..., target=...)` for a destination element or
supply `x` and `y` offsets.

Read and write clipboard text with `get_text_from_clipboard()` and
`set_text_to_clipboard(text)`. Grant the Playwright context
`clipboard-read` and `clipboard-write` permissions for the tested origin.
Use HTTPS or localhost for the browser Clipboard API.
