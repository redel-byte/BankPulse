import io
import logging
import tempfile
import unittest
from logging.handlers import RotatingFileHandler
from pathlib import Path

from bankpulse.core.logging import AppLogger, SafeFormatter


class LoggingTests(unittest.TestCase):
    def setUp(self):
        self.root = logging.getLogger()
        self.original_handlers = self.root.handlers[:]
        self.original_level = self.root.level
        self.root.handlers = []
        self.temp = tempfile.TemporaryDirectory()

    def tearDown(self):
        for handler in self.root.handlers:
            handler.close()
        self.root.handlers = self.original_handlers
        self.root.setLevel(self.original_level)
        self.temp.cleanup()

    def test_configuration_is_idempotent_and_preserves_existing_handlers(self):
        external = logging.StreamHandler(io.StringIO())
        self.root.addHandler(external)
        AppLogger(self.temp.name).configure()
        AppLogger(self.temp.name).configure()
        self.assertEqual(len(self.root.handlers), 3)
        self.assertIn(external, self.root.handlers)

    def test_level_and_module_name_reach_console_and_rotating_file(self):
        AppLogger(self.temp.name, logging.DEBUG).configure()
        console = next(
            h for h in self.root.handlers if not isinstance(h, RotatingFileHandler)
        )
        output = io.StringIO()
        console.setStream(output)
        AppLogger.get_logger("bankpulse.test").debug("Test event")
        contents = Path(self.temp.name, "app.log").read_text(encoding="utf-8")
        for text in (contents, output.getvalue()):
            self.assertIn("DEBUG", text)
            self.assertIn("bankpulse.test", text)
            self.assertIn("Test event", text)
        file_handler = next(
            h for h in self.root.handlers if isinstance(h, RotatingFileHandler)
        )
        self.assertEqual(file_handler.maxBytes, 5 * 1024 * 1024)
        self.assertEqual(file_handler.backupCount, 5)

    def test_exception_values_are_not_written(self):
        AppLogger(self.temp.name).configure()
        try:
            raise ValueError("private SQL parameter")
        except ValueError:
            logging.getLogger("bankpulse.test").exception("Operation failed")
        contents = Path(self.temp.name, "app.log").read_text(encoding="utf-8")
        self.assertIn("ValueError", contents)
        self.assertIn("test_exception_values_are_not_written", contents)
        self.assertNotIn("private SQL parameter", contents)

    def test_rotation_keeps_a_backup(self):
        AppLogger(self.temp.name).configure()
        handler = next(
            h for h in self.root.handlers if isinstance(h, RotatingFileHandler)
        )
        handler.maxBytes = 120
        for _ in range(5):
            logging.getLogger("bankpulse.test").info("Rotation test event")
        self.assertTrue(Path(self.temp.name, "app.log.1").exists())

    def test_formatter_omits_chained_exception_values(self):
        try:
            try:
                raise ValueError("secret inner")
            except ValueError as error:
                raise RuntimeError("secret outer") from error
        except RuntimeError:
            import sys

            formatted = SafeFormatter().formatException(sys.exc_info())
        self.assertIn("RuntimeError", formatted)
        self.assertNotIn("secret", formatted)

    def test_cached_exception_text_from_other_handlers_is_discarded(self):
        record = logging.LogRecord(
            "bankpulse.test", logging.ERROR, __file__, 1, "Failed", (), None
        )
        record.exc_text = "cached private SQL parameter"
        self.assertNotIn("private", SafeFormatter().format(record))
