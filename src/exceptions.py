"""Custom exception hierarchy for LifeOS.

Separating domain exceptions from unexpected technical failures lets the
Streamlit UI present clear, user-friendly messages without exposing raw
tracebacks.
"""


class LifeOSError(Exception):
    """Base exception for all LifeOS domain and application errors."""


class ValidationError(LifeOSError):
    """Raised when user input or model data fails validation."""


class NotFoundError(LifeOSError):
    """Raised when a requested record does not exist in SQLite."""


class DatabaseError(LifeOSError):
    """Raised when a SQLite database operation fails."""


class ConstraintViolationError(DatabaseError):
    """Raised when a database integrity or foreign key constraint is violated."""


class OllamaError(LifeOSError):
    """Base exception for Ollama integration errors."""


class OllamaConnectionError(OllamaError):
    """Raised when the local Ollama server cannot be reached or times out."""


class OllamaModelUnavailableError(OllamaError):
    """Raised when the configured Ollama model is missing or not pulled."""


class OllamaResponseError(OllamaError):
    """Raised when Ollama returns an unexpected or invalid response payload."""
