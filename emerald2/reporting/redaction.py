import json
import re
from threading import Lock
from urllib.parse import quote, quote_plus

from allure_commons import hookimpl

MASK = "***"
SENSITIVE = {
    "authorization",
    "proxy_authorization",
    "cookie",
    "set_cookie",
    "password",
    "passwd",
    "access_token",
    "refresh_token",
    "id_token",
    "token",
    "secret",
    "client_secret",
    "api_key",
    "x_api_key",
    "x_csrf_token",
}


def is_sensitive(key):
    normalized = key.lower().replace("-", "_")
    return normalized in SENSITIVE or normalized.endswith(
        ("_token", "_password", "_secret")
    )


def _normalize_field(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower().replace("-", "_")


def _text_forms(value):
    return (
        value,
        quote(value, safe=""),
        quote_plus(value),
        json.dumps(value, ensure_ascii=False)[1:-1],
        json.dumps(value, ensure_ascii=True)[1:-1],
        repr(value)[1:-1],
    )


class ReportRedaction:
    def __init__(self):
        self._lock = Lock()
        self.reset()

    def configure(self, *, fields=(), paths=()):
        """Set extra sensitive field names and slash paths with optional * segments."""
        paths = tuple(paths)
        if any(not path.startswith("/") for path in paths):
            raise ValueError("Redaction paths must start with '/'")
        self._rules = (
            frozenset(_normalize_field(name) for name in fields),
            tuple(tuple(path[1:].split("/")) for path in paths),
        )

    def register(self, *values: str):
        """Mask exact secret values in free text for the current process."""
        self._register(values, learned=False)

    def _register(self, values, *, learned):
        forms = {form for value in values if value for form in _text_forms(value)}
        if not forms:
            return
        with self._lock:
            registered = self._learned if learned else self._forms
            if forms.issubset(registered):
                return
            registered.update(forms)
            alternatives = []
            for form in sorted(self._forms | self._learned, key=len, reverse=True):
                escaped = re.escape(form)
                if form in self._forms:
                    alternatives.append(escaped)
                else:
                    alternatives.append(rf"(?<!\w){escaped}(?!\w)")
            self._pattern = re.compile("|".join(alternatives))

    def reset(self):
        with self._lock:
            self.configure()
            self._forms = set()
            self._learned = set()
            self._pattern = None

    def text(self, value, mask=MASK):
        pattern = self._pattern
        return pattern.sub(lambda _: mask, value) if pattern and value else value

    def sensitive_path(self, path):
        fields, paths = self._rules
        if any(
            name in fields or is_sensitive(name) for name in map(_normalize_field, path)
        ):
            return True
        return any(
            len(rule) <= len(path)
            and all(part == "*" or part == segment for part, segment in zip(rule, path))
            for rule in paths
        )

    def learn(self, value, path=()):
        self._register(self._sensitive_values(value, path), learned=True)

    def _sensitive_values(self, value, path):
        if isinstance(value, dict):
            for key, child in value.items():
                yield from self._sensitive_values(child, (*path, str(key)))
        elif isinstance(value, (list, tuple)):
            for index, child in enumerate(value):
                yield from self._sensitive_values(child, (*path, str(index)))
        elif (
            self.sensitive_path(path)
            and type(value) in (str, int, float)
            and value != MASK
        ):
            yield str(value)

    def value(self, value, path=(), mask=MASK):
        self.learn(value, path)
        return self._mask_value(value, path, mask)

    def _mask_value(self, value, path, mask):
        if self.sensitive_path(path):
            return mask
        if isinstance(value, dict):
            return {
                self.text(str(key), mask): self._mask_value(
                    child, (*path, str(key)), mask
                )
                for key, child in value.items()
            }
        if isinstance(value, (list, tuple)):
            children = [
                self._mask_value(child, (*path, str(index)), mask)
                for index, child in enumerate(value)
            ]
            return tuple(children) if isinstance(value, tuple) else children
        if isinstance(value, str):
            return self.text(value, mask)
        if value is None or isinstance(value, (bool, int, float)):
            pattern = self._pattern
            return mask if pattern and pattern.fullmatch(str(value)) else value
        return f"<{type(value).__name__}>"


redaction = ReportRedaction()


class AllureRedaction:
    @staticmethod
    def _redact_item(item):
        item.name = redaction.text(item.name)
        if item.statusDetails is not None:
            item.statusDetails.message = redaction.text(item.statusDetails.message)
            item.statusDetails.trace = redaction.text(item.statusDetails.trace)
        for parameter in item.parameters:
            path = (parameter.name,) if parameter.name is not None else ()
            parameter.value = redaction.value(parameter.value, path)
            parameter.name = redaction.text(parameter.name)
        for step in item.steps:
            AllureRedaction._redact_item(step)

    @hookimpl(tryfirst=True)
    def report_result(self, result):
        self._redact_item(result)

    @hookimpl(tryfirst=True)
    def report_container(self, container):
        for item in (*container.befores, *container.afters):
            self._redact_item(item)
