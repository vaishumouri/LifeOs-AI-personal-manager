"""Centralized logging configuration for LifeOS."""

from __future__ import annotations

import logging
from pathlib import Path

from config import CONFIG


def setup_logging(log_level: str | None = None, log_file: Path | None = None) -> logging.Logger:
    """Configure rotating-safe file and console logging for LifeOS.

    Avoids duplicating handlers if called repeatedly (e.g. during Streamlit reruns).
    """
    logger = logging.getLogger("lifeos")
    if logger.handlers:
        return logger

    level_name = (log_level or CONFIG.log_level).upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    target_file = log_file or CONFIG.log_file_path
    try:
        target_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(target_file, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        # Keep console logging active even if file system is read-only
        logger.warning("Could not open log file at %s; continuing with console logging.", target_file)

    logger.propagate = False
    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the `lifeos` namespace."""
    setup_logging()
    return logging.getLogger(f"lifeos.{name}")
