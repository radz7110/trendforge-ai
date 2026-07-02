"""TrendForge AI — Custom exception hierarchy."""


class TrendForgeError(Exception):
    """Base exception for all TrendForge AI errors."""

    def __init__(self, message: str, *, code: str | None = None) -> None:
        self.message = message
        self.code = code
        super().__init__(message)


# --- Data Errors ---
class DataCollectionError(TrendForgeError):
    """Raised when a data collector fails."""


class DataValidationError(TrendForgeError):
    """Raised when collected data fails validation."""


class DataStorageError(TrendForgeError):
    """Raised when storing data fails."""


# --- API Errors ---
class APIError(TrendForgeError):
    """Base API error."""


class RateLimitError(APIError):
    """Raised when an external API rate limit is hit."""


class AuthenticationError(APIError):
    """Raised when API authentication fails."""


# --- Model Errors ---
class ModelError(TrendForgeError):
    """Base model/inference error."""


class ModelNotReadyError(ModelError):
    """Raised when a model is queried before training/loading."""


class InferenceError(ModelError):
    """Raised when model inference fails."""


# --- Configuration Errors ---
class ConfigurationError(TrendForgeError):
    """Raised when configuration is invalid or missing."""
