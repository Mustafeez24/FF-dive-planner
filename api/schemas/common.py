from pydantic import BaseModel


class ErrorDetail(BaseModel):
    message: str
    problems: list[str] = []


class ErrorResponse(BaseModel):
    detail: ErrorDetail


class Health(BaseModel):
    status: str
    service: str
