"""Unit tests for text and structured JSON logging formatters."""

import json
import logging

from app.utils.logger import JsonFormatter, get_logger


def test_default_text_logger_formatter(monkeypatch):
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    name = "youto.test.text"
    log = logging.getLogger(name)
    log.handlers.clear()

    configured = get_logger(name)
    record = configured.makeRecord(
        name=name,
        level=logging.INFO,
        fn="test.py",
        lno=1,
        msg="hello %s",
        args=("world",),
        exc_info=None,
    )
    formatted = configured.handlers[0].formatter.format(record)
    assert "INFO" in formatted
    assert "hello world" in formatted
    assert not isinstance(configured.handlers[0].formatter, JsonFormatter)


def test_json_logger_formatter(monkeypatch):
    monkeypatch.setenv("LOG_FORMAT", "json")
    name = "youto.test.json"
    log = logging.getLogger(name)
    log.handlers.clear()

    configured = get_logger(name)
    record = configured.makeRecord(
        name=name,
        level=logging.WARNING,
        fn="test.py",
        lno=1,
        msg="disk %s",
        args=("full",),
        exc_info=None,
    )
    formatted = configured.handlers[0].formatter.format(record)
    parsed = json.loads(formatted)
    assert parsed["level"] == "WARNING"
    assert parsed["logger"] == name
    assert parsed["message"] == "disk full"
    assert parsed["timestamp"].endswith("Z")
