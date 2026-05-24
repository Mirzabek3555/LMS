"""Middleware: activity logging, request tracing."""
import logging
import time

logger = logging.getLogger("apps")


class ActivityLogMiddleware:
    """Log every authenticated API request with timing."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = int((time.monotonic() - start) * 1000)

        if request.path.startswith("/api/") and hasattr(request, "user") and request.user.is_authenticated:
            logger.info(
                "API %s %s → %s  [%dms]  user=%s",
                request.method,
                request.path,
                response.status_code,
                duration_ms,
                request.user.id,
            )
        return response
