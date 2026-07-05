from __future__ import annotations


class babyError(Exception):
    """Base class for all baby application errors."""

    def __init__(self, message: str, code: str = "baby_ERROR") -> None:
        super().__init__(message)
        self.code = code


class ServiceUnavailableError(babyError):
    """External tool or service (brew, docker, etc.) is not installed or reachable."""

    def __init__(self, service: str, reason: str = "") -> None:
        super().__init__(
            f"Service unavailable: {service}" + (f" — {reason}" if reason else ""),
            code="SERVICE_UNAVAILABLE",
        )
        self.service = service


class ProviderError(babyError):
    """An AI provider failed to respond or returned an unexpected result."""

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(f"Provider '{provider}': {message}", code="PROVIDER_ERROR")
        self.provider = provider


class ConfigurationError(babyError):
    """Invalid or missing required configuration."""

    def __init__(self, key: str, reason: str) -> None:
        super().__init__(f"Configuration error for '{key}': {reason}", code="CONFIG_ERROR")
        self.key = key
