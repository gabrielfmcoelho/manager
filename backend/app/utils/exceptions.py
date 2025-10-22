"""Custom exceptions."""


class AppException(Exception):
    """Base application exception."""

    def __init__(self, message: str = "An error occurred", status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class UnauthorizedException(AppException):
    """Unauthorized exception."""

    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, status_code=401)


class ForbiddenException(AppException):
    """Forbidden exception."""

    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, status_code=403)


class NotFoundException(AppException):
    """Not found exception."""

    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class BadRequestException(AppException):
    """Bad request exception."""

    def __init__(self, message: str = "Bad request"):
        super().__init__(message, status_code=400)


class ConflictException(AppException):
    """Conflict exception."""

    def __init__(self, message: str = "Resource already exists"):
        super().__init__(message, status_code=409)


class WhatsAppAPIException(AppException):
    """WhatsApp API exception."""

    def __init__(self, message: str = "WhatsApp API error"):
        super().__init__(message, status_code=502)


class ValidationException(AppException):
    """Validation exception."""

    def __init__(self, message: str = "Validation error"):
        super().__init__(message, status_code=422)
