class ConfigError(Exception):
    """Invalid configuration, with one line per error."""

    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors
