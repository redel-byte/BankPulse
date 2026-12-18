import logging
import traceback
from copy import copy
from logging.handlers import RotatingFileHandler
from pathlib import Path


class SafeFormatter(logging.Formatter):
    """Keep traceback locations without exposing exception values or SQL parameters."""

    def format(self, record):
        record = copy(record)
        record.exc_text = None
        return super().format(record)

    def formatException(self, exc_info):
        exception_type, _, tb = exc_info
        frames = (
            f'  File "{frame.f_code.co_filename}", line {line}, in {frame.f_code.co_name}\n'
            for frame, line in traceback.walk_tb(tb)
        )
        return "".join(frames) + exception_type.__name__


class AppLogger:
    def __init__(self, log_dir: str = "logs", level: int = logging.INFO) -> None:
        self.log_dir = Path(log_dir)
        self.level = level

    def configure(self) -> None:
        root = logging.getLogger()
        if any(
            getattr(handler, "_bankpulse_handler", False) for handler in root.handlers
        ):
            return

        self.log_dir.mkdir(parents=True, exist_ok=True)
        formatter = SafeFormatter(
            "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"
        )
        file_handler = RotatingFileHandler(
            self.log_dir / "app.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        console = logging.StreamHandler()
        for handler in (console, file_handler):
            handler.setLevel(self.level)
            handler.setFormatter(formatter)
            handler._bankpulse_handler = True
            root.addHandler(handler)
        root.setLevel(self.level)

    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        return logging.getLogger(name)
