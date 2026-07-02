"""Shared utilities for TrendForge AI — config, logging, storage, exceptions, and types."""

from shared.config import Settings, settings
from shared.exceptions import TrendForgeError
from shared.logging import get_logger, setup_logging
from shared.storage import LocalStorage, get_storage
from shared.types import HealthCheck, PaginatedResponse, PaginationParams

__all__ = [
    "Settings",
    "settings",
    "TrendForgeError",
    "get_logger",
    "setup_logging",
    "LocalStorage",
    "get_storage",
    "HealthCheck",
    "PaginatedResponse",
    "PaginationParams",
]
