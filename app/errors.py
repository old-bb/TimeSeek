# -*- coding: utf-8 -*-
"""Application error type shared by services and the HTTP layer."""
from __future__ import annotations


class AppError(Exception):
    """An expected, user-visible error.

    code      stable machine readable code, e.g. NOT_READY / CHANNEL_UNAVAILABLE
    message   Chinese human readable message shown in the UI
    status    HTTP status
    retryable whether retrying the same action may help
    """

    def __init__(self, code: str, message: str, status: int = 400, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.retryable = retryable

    def as_dict(self) -> dict:
        return {"code": self.code, "message": self.message, "retryable": self.retryable}
