"""Velox HTTP & framework exceptions."""
from __future__ import annotations

HTTP_STATUS_PHRASES: dict[int, str] = {
    200: "OK",
    201: "Created",
    202: "Accepted",
    204: "No Content",
    301: "Moved Permanently",
    302: "Found",
    304: "Not Modified",
    307: "Temporary Redirect",
    308: "Permanent Redirect",
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    409: "Conflict",
    413: "Payload Too Large",
    415: "Unsupported Media Type",
    422: "Unprocessable Entity",
    429: "Too Many Requests",
    500: "Internal Server Error",
    502: "Bad Gateway",
    503: "Service Unavailable",
}


class VeloxError(Exception):
    """Base exception for all Velox framework errors."""


class HTTPException(VeloxError):
    """Structured HTTP error convertible to a JSON or HTML response."""

    def __init__(self, code: int = 500, description: str | None = None, headers: dict[str, str] | None = None):
        self.code = int(code)
        self.name = HTTP_STATUS_PHRASES.get(self.code, "Error")
        self.description = description or self.name
        self.headers = dict(headers or {})
        super().__init__(f"{self.code} {self.name}: {self.description}")


def abort(code: int, description: str | None = None, headers: dict[str, str] | None = None) -> None:
    """Immediately raise an HTTPException with the given status code."""
    raise HTTPException(code=code, description=description, headers=headers)
