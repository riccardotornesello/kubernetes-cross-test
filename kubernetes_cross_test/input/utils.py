import os
import sys
from typing import Any

import yaml
from pydantic import ValidationError

from .errors import ConfigError
from .models import RootConfig


def format_pydantic_error(err: dict) -> str:
    """
    Formats a Pydantic error as a readable line, prefixed by its location.
    Example: ('clusters', 0, 'name') -> 'clusters.0.name: ...'.
    """
    loc_path = ".".join(str(x) for x in err["loc"])
    exc = (err.get("ctx") or {}).get("error")
    msg = str(exc) if isinstance(exc, ValueError) else err["msg"]
    return f"{loc_path}: {msg}" if loc_path else msg


def validate_data(raw_data: Any, base_dir: str | None = None) -> RootConfig:
    """
    Validates the configuration. `base_dir` is the directory relative paths
    are resolved against (default: the working directory).

    Raises:
        ConfigError: With one line per validation error.
    """
    if raw_data is None:
        raise ConfigError(["configuration is empty"])
    if not isinstance(raw_data, dict):
        raise ConfigError(
            [f"configuration must be a mapping, got {type(raw_data).__name__}"]
        )

    try:
        return RootConfig.model_validate(
            raw_data, context={"base_dir": base_dir or os.getcwd()}
        )
    except ValidationError as e:
        raise ConfigError([format_pydantic_error(err) for err in e.errors()]) from e


def validate_config_file(file_path: str) -> RootConfig:
    """
    Loads and validates a YAML configuration file.

    Raises:
        ConfigError: If the file cannot be read or is not valid.
    """
    try:
        with open(file_path, "r") as f:
            raw_data = yaml.safe_load(f)
    except OSError as e:
        raise ConfigError([f"cannot read configuration file: {e}"]) from e
    except yaml.YAMLError as e:
        raise ConfigError([f"invalid YAML in {file_path}: {e}"]) from e

    return validate_data(raw_data, base_dir=os.path.dirname(os.path.abspath(file_path)))


def load_config_or_exit(file_path: str) -> RootConfig:
    """Like `validate_config_file`, but prints the errors and exits."""
    try:
        return validate_config_file(file_path)
    except ConfigError as e:
        print(f"Invalid configuration {file_path}:", file=sys.stderr)
        for line in e.errors:
            print(f"  {line}", file=sys.stderr)
        sys.exit(1)
