"""Domain errors. Controllers translate these into HTTP responses."""


class FarmAssistantError(Exception):
    """Base class for all expected errors."""


class ConfigurationError(FarmAssistantError):
    """Missing/invalid configuration (e.g. no API key)."""


class ModelNotAvailableError(FarmAssistantError):
    """The trained CNN model file is missing or cannot be loaded."""


class InvalidImageError(FarmAssistantError):
    """The uploaded file is not a readable image."""


class ServiceUnavailableError(FarmAssistantError):
    """A dependency (Qdrant, LLM provider) is unreachable or failed."""


class ThreadNotFoundError(FarmAssistantError):
    """Unknown diagnosis thread id."""


class ThreadNotWaitingError(FarmAssistantError):
    """The thread is not waiting for human review."""
