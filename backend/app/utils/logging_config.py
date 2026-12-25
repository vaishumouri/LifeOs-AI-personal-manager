"""Structured logging configuration for LifeOS FastAPI backend."""

from __future__ import annotations

import logging
from pathlib import Path

from app.config import CONFIG


def setup_logging(log_level: str | None = None, log_file: Path | None = None) -> logging.Logger:
    logger = logging.getLogger("lifeos_api")
    if logger.handlers:
        return logger

    level_name = (log_level or CONFIG.log_level).upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(formatter)
    logger.addHandler(console)

    target = log_file or CONFIG.log_file_path
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(target, encoding="utf-8")
        fh.setLevel(level)
        fh.setFormatter(formatter)
        logger.addHandler(fh)
    except OSError:
        logger.warning("Could not write log file at %s; continuing with console logging.", target)

    logger.propagate = False
    return logger


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(f"lifeos_api.{name}")
