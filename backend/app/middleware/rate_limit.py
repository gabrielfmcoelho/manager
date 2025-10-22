"""Rate limiting middleware."""

import logging
import time
from collections import defaultdict
from typing import Callable, Dict, Tuple

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings
from app.schemas.common import ErrorResponse

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to implement rate limiting for API requests.

    This middleware supports both Redis-based (distributed) and in-memory
    (single-instance) rate limiting based on configuration.

    Rate limits are applied per client IP address.
    """

    def __init__(self, app, redis_client=None):
        """
        Initialize the rate limit middleware.

        Args:
            app: The FastAPI application
            redis_client: Optional Redis client for distributed rate limiting
        """
        super().__init__(app)
        self.redis_client = redis_client
        self.use_redis = redis_client is not None

        # In-memory storage for rate limiting (fallback)
        # Format: {client_ip: (request_count, window_start_time)}
        self._requests: Dict[str, Tuple[int, float]] = defaultdict(lambda: (0, time.time()))

        # Rate limit configuration
        self.enabled = settings.rate_limit_enabled
        self.max_requests = settings.rate_limit_per_minute
        self.window_seconds = 60  # 1 minute window

        if self.enabled:
            if self.use_redis:
                logger.info("Rate limiting enabled with Redis backend")
            else:
                logger.info("Rate limiting enabled with in-memory backend")
        else:
            logger.info("Rate limiting is disabled")

    def _get_client_identifier(self, request: Request) -> str:
        """
        Get a unique identifier for the client.

        Args:
            request: The incoming request

        Returns:
            Client identifier (IP address)
        """
        # Use X-Forwarded-For header if behind a proxy, otherwise use client IP
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        return request.client.host if request.client else "unknown"

    async def _check_rate_limit_redis(self, client_id: str) -> Tuple[bool, int, int]:
        """
        Check rate limit using Redis.

        Args:
            client_id: The client identifier

        Returns:
            Tuple of (is_allowed, current_count, remaining)
        """
        key = f"rate_limit:{client_id}"

        try:
            # Increment the counter
            current = await self.redis_client.incr(key)

            # Set expiration on first request
            if current == 1:
                await self.redis_client.expire(key, self.window_seconds)

            # Check if rate limit exceeded
            is_allowed = current <= self.max_requests
            remaining = max(0, self.max_requests - current)

            return is_allowed, current, remaining

        except Exception as exc:
            # If Redis fails, log error and allow the request
            logger.error(f"Redis rate limit check failed: {exc}", exc_info=True)
            return True, 0, self.max_requests

    def _check_rate_limit_memory(self, client_id: str) -> Tuple[bool, int, int]:
        """
        Check rate limit using in-memory storage.

        Args:
            client_id: The client identifier

        Returns:
            Tuple of (is_allowed, current_count, remaining)
        """
        current_time = time.time()
        request_count, window_start = self._requests[client_id]

        # Check if we need to reset the window
        if current_time - window_start >= self.window_seconds:
            # Reset the window
            request_count = 0
            window_start = current_time

        # Increment the counter
        request_count += 1
        self._requests[client_id] = (request_count, window_start)

        # Check if rate limit exceeded
        is_allowed = request_count <= self.max_requests
        remaining = max(0, self.max_requests - request_count)

        # Clean up old entries to prevent memory leak
        if len(self._requests) > 10000:  # Arbitrary limit
            self._cleanup_old_entries(current_time)

        return is_allowed, request_count, remaining

    def _cleanup_old_entries(self, current_time: float) -> None:
        """
        Remove old entries from in-memory storage.

        Args:
            current_time: Current timestamp
        """
        keys_to_remove = [
            client_id
            for client_id, (_, window_start) in self._requests.items()
            if current_time - window_start >= self.window_seconds
        ]

        for client_id in keys_to_remove:
            del self._requests[client_id]

        if keys_to_remove:
            logger.debug(f"Cleaned up {len(keys_to_remove)} old rate limit entries")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and apply rate limiting.

        Args:
            request: The incoming request
            call_next: The next middleware or route handler

        Returns:
            The response, or a 429 error if rate limit exceeded
        """
        # Skip rate limiting if disabled
        if not self.enabled:
            return await call_next(request)

        # Skip rate limiting for health check and docs endpoints
        if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)

        # Get client identifier
        client_id = self._get_client_identifier(request)

        # Check rate limit
        if self.use_redis:
            is_allowed, current_count, remaining = await self._check_rate_limit_redis(client_id)
        else:
            is_allowed, current_count, remaining = self._check_rate_limit_memory(client_id)

        # Log rate limit check
        logger.debug(
            f"Rate limit check for {client_id}: {current_count}/{self.max_requests} "
            f"(allowed: {is_allowed})",
            extra={
                "client_id": client_id,
                "current_count": current_count,
                "max_requests": self.max_requests,
                "is_allowed": is_allowed,
            },
        )

        # If rate limit exceeded, return 429 error
        if not is_allowed:
            logger.warning(
                f"Rate limit exceeded for {client_id}: {current_count}/{self.max_requests}",
                extra={
                    "client_id": client_id,
                    "current_count": current_count,
                    "max_requests": self.max_requests,
                    "path": request.url.path,
                },
            )

            error_response = ErrorResponse(
                code="RATE_LIMIT_EXCEEDED",
                message=f"Rate limit exceeded. Maximum {self.max_requests} requests per minute.",
                details={
                    "limit": self.max_requests,
                    "window": f"{self.window_seconds}s",
                    "current": current_count,
                },
            )

            response = JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=error_response.model_dump(),
            )

            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(self.max_requests)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(int(time.time() + self.window_seconds))

            return response

        # Process the request
        response = await call_next(request)

        # Add rate limit headers to successful responses
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time() + self.window_seconds))

        return response
