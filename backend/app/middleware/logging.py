"""Logging middleware for request/response tracking."""

import logging
import time
import traceback
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all incoming requests and outgoing responses.

    This middleware:
    - Generates a unique request_id for tracing
    - Logs request details (method, path, client IP)
    - Measures and logs request duration
    - Logs response status codes
    - Logs errors with full traceback
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and log relevant information.

        Args:
            request: The incoming request
            call_next: The next middleware or route handler

        Returns:
            The response from the route handler
        """
        # Generate unique request ID for tracing
        request_id = str(uuid.uuid4())

        # Add request_id to request state for use in other parts of the app
        request.state.request_id = request_id

        # Get client information
        client_host = request.client.host if request.client else "unknown"

        # Log request start
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "query_params": str(request.query_params),
                "client_host": client_host,
                "user_agent": request.headers.get("user-agent", "unknown"),
            },
        )

        # Track request start time
        start_time = time.time()

        try:
            # Process the request
            response = await call_next(request)

            # Calculate duration
            duration = time.time() - start_time

            # Log successful response
            logger.info(
                f"Request completed: {request.method} {request.url.path} - "
                f"Status: {response.status_code} - Duration: {duration:.3f}s",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration": duration,
                    "client_host": client_host,
                },
            )

            # Add request_id to response headers for client-side tracing
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as exc:
            # Calculate duration even for failed requests
            duration = time.time() - start_time

            # Log error with full traceback
            logger.error(
                f"Request failed: {request.method} {request.url.path} - "
                f"Error: {str(exc)} - Duration: {duration:.3f}s",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration": duration,
                    "client_host": client_host,
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                },
                exc_info=True,
            )

            # Re-raise the exception to be handled by exception handlers
            raise
