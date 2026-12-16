from inspect import currentframe

from emerald2.reporting.redaction import redaction


class SoftAssert:
    def __init__(self):
        self.errors = []

    def add_exception(self, message=None):
        caller = currentframe().f_back
        details = f"{caller.f_code.co_filename}:{caller.f_lineno}: {message}"
        self.errors.append(redaction.text(details))

    def soft_assert(
        self, checker_function, common_arguments, argument_for_loop=None, message=None
    ):
        if not callable(checker_function):
            raise ValueError("checker_function must be callable")  # noqa: TRY004
        arguments = (
            [()]
            if argument_for_loop is None
            else [(item,) for item in argument_for_loop]
        )
        if not arguments:
            raise ValueError("argument_for_loop must contain at least one item")
        for prefix in arguments:
            try:
                checker_function(*prefix, *common_arguments)
            except AssertionError as error:
                self.add_exception(error if message is None else message)

    def report_exceptions(self):
        if self.errors:
            details = "\n".join(
                f"{index}. {redaction.text(error)}"
                for index, error in enumerate(self.errors, 1)
            )
            raise AssertionError(
                f"Failed assertions count: [{len(self.errors)}]\n{details}"
            )

    def assert_all(self):
        self.report_exceptions()
