"""Logging configuration for the code-quality utility."""
import logging
from pathlib import Path
from typing import Union

LOG_FORMAT = '%(asctime)s - %(levelname)s - %(name)s - %(message)s'


def setup_logging(log_file: Union[str, Path] = 'logs/app.log', level: int = logging.INFO) -> Path:
    """
    Configure the root logger to write to a file and to the console (warnings only).

    Args:
        log_file: Path of the log file; parent directories are created if needed
        level: Minimum level written to the log file

    Returns:
        Path of the configured log file
    """
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()

    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
    root.addHandler(console_handler)

    return log_path


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name)