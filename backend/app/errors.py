"""The one error type services raise. Routes turn it into an HTTP answer."""

NOT_FOUND = "Not found"


class AppError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message
        super().__init__(message)
