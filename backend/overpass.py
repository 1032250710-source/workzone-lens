"""Resilient access to public OpenStreetMap Overpass instances."""

import logging
import os
import threading
from typing import Callable, TypeVar

import osmnx as ox

logger = logging.getLogger(__name__)
T = TypeVar("T")

# These global-data instances are listed by the OpenStreetMap community.
# Keep the request radius small and avoid repeated calls.
_DEFAULT_ENDPOINTS = (
    "https://overpass.private.coffee/api",
    "https://maps.mail.ru/osm/tools/overpass/api",
)

# OSMnx stores the endpoint in process-wide settings. Serialize temporary
# endpoint changes so concurrent requests cannot overwrite each other's URL.
_OVERPASS_LOCK = threading.Lock()


class OverpassUnavailableError(RuntimeError):
    """Raised when all configured public Overpass instances are unavailable."""


def run_overpass_query(
    operation_fn: Callable[[], T],
    operation: str = "OpenStreetMap query",
) -> T:
    """Run an OSMnx query against a small, ordered set of public instances."""

    configured = os.getenv("OVERPASS_API_URL", "").strip().rstrip("/")
    endpoints = ([configured] if configured else []) + list(_DEFAULT_ENDPOINTS)

    # Remove duplicates while preserving order and normalize interpreter suffixes.
    normalized = []
    for endpoint in endpoints:
        endpoint = endpoint.rstrip("/")
        if endpoint.endswith("/interpreter"):
            endpoint = endpoint[:-len("/interpreter")]
        if endpoint and endpoint not in normalized:
            normalized.append(endpoint)

    failures = []

    with _OVERPASS_LOCK:
        original_url = ox.settings.overpass_url
        original_timeout = ox.settings.requests_timeout
        original_rate_limit = ox.settings.overpass_rate_limit

        try:
            # These listed public instances do not use OSMnx's slot-management
            # status protocol. Skip status polling and bound each actual query.
            ox.settings.overpass_rate_limit = False
            ox.settings.requests_timeout = 40

            for endpoint in normalized:
                ox.settings.overpass_url = endpoint
                try:
                    result = operation_fn()
                    logger.info("%s succeeded using %s", operation, endpoint)
                    return result
                except Exception as error:
                    message = f"{endpoint}: {type(error).__name__}: {error}"
                    failures.append(message[:300])
                    logger.warning("%s failed using %s: %s", operation, endpoint, error)

            summary = " | ".join(failures)
            raise OverpassUnavailableError(
                f"{operation} failed on all configured Overpass instances. "
                f"Details: {summary}"
            )
        finally:
            ox.settings.overpass_url = original_url
            ox.settings.requests_timeout = original_timeout
            ox.settings.overpass_rate_limit = original_rate_limit
