"""Application-domain errors shared by route modules and exception handlers."""


class AppError(Exception):
    """An expected API error with stable machine and human-readable fields."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)
