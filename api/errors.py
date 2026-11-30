from fastapi import HTTPException


class ApiError(HTTPException):
    """An error safe to show to the user: a plain message and, optionally, a list of specific problems."""

    def __init__(self, status_code: int, message: str, problems: list[str] | None = None):
        super().__init__(status_code=status_code, detail={"message": message, "problems": problems or []})
