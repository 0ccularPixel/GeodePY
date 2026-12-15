"""Diagnostics shared by the GeodePy compiler and tooling."""

from __future__ import annotations


class GeodePyError(Exception):
    """An actionable error associated with GeodePy source or project input."""

    def __init__(
        self,
        message: str,
        *,
        filename: str | None = None,
        line: int | None = None,
        code: str = "GEODEPY_ERROR",
    ) -> None:
        self.message = message
        self.filename = filename
        self.line = line
        self.code = code
        super().__init__(message)

    def __str__(self) -> str:
        location = self.filename or "<unknown>"
        if self.line is not None:
            location += f":{self.line}"
        return f"{location}: [{self.code}] {self.message}"
