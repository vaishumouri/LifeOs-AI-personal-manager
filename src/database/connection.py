"""SQLite connection and transaction management helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from config import CONFIG
from src.exceptions import ConstraintViolationError, DatabaseError
from src.logging_config import get_logger

logger = get_logger("database.connection")


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Create a configured SQLite3 connection with foreign keys enforced."""
    target = Path(db_path) if db_path is not None else CONFIG.database_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


class DatabaseManager:
    """Reusable SQLite database manager supporting safe transactions."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else CONFIG.database_path

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection wrapped in an automatic transaction."""
        conn: sqlite3.Connection | None = None
        try:
            conn = get_connection(self.db_path)
            yield conn
            conn.commit()
        except sqlite3.IntegrityError as exc:
            if conn is not None:
                conn.rollback()
            logger.error("SQLite integrity error on %s: %s", self.db_path, exc)
            raise ConstraintViolationError(
                "The operation violated a data constraint or referenced a missing record."
            ) from exc
        except sqlite3.Error as exc:
            if conn is not None:
                conn.rollback()
            logger.error("SQLite database error on %s: %s", self.db_path, exc)
            raise DatabaseError("A database error occurred while saving or reading data.") from exc
        finally:
            if conn is not None:
                conn.close()
