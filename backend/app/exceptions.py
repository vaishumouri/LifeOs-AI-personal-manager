"""Domain exception hierarchy for LifeOS FastAPI backend."""


class LifeOSError(Exception):
    """Base exception for domain errors."""


class ValidationError(LifeOSError):
    """Raised on domain validation failures."""


class NotFoundError(LifeOSError):
    """Raised when a requested record is not found."""


class AuthenticationError(LifeOSError):
    """Raised when credentials or session tokens are invalid."""


class ConflictError(LifeOSError):
    """Raised when attempting to create a duplicate unique resource."""


class DatabaseError(LifeOSError):
    """Raised when SQLite encounters a technical error."""


class ConstraintViolationError(DatabaseError):
    """Raised when a SQLite FK/CHECK/UNIQUE constraint fails."""


class OllamaError(LifeOSError):
    """Base exception for Ollama integration errors."""


class OllamaConnectionError(OllamaError):
    """Raised when Ollama is unreachable or times out."""


class OllamaModelUnavailableError(OllamaError):
    """Raised when the configured Ollama model is missing."""


class OllamaResponseError(OllamaError):
    """Raised when Ollama returns malformed or empty JSON."""
