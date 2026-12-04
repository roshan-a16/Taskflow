"""Centralized exception handling: every error has the shape {"detail": str, "errors": [...]?}."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError, PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("taskflow")


class AppError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail


class NotFound(AppError):
    def __init__(self, what: str = "Resource"):
        super().__init__(404, f"{what} not found")


class Forbidden(AppError):
    def __init__(self, detail: str = "You do not have permission to perform this action"):
        super().__init__(403, detail)


class Conflict(AppError):
    def __init__(self, detail: str):
        super().__init__(409, detail)


class BadRequest(AppError):
    def __init__(self, detail: str):
        super().__init__(400, detail)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        errors = []
        for e in exc.errors():
            loc = [str(p) for p in e["loc"] if p not in ("body", "query", "path")]
            msg = e["msg"].removeprefix("Value error, ")
            errors.append({"field": ".".join(loc), "message": msg})
        summary = "; ".join(f"{x['field']}: {x['message']}" if x["field"] else x["message"] for x in errors)
        return JSONResponse({"detail": summary or "Validation failed", "errors": errors}, status_code=422)

    @app.exception_handler(DuplicateKeyError)
    async def duplicate_error(_: Request, exc: DuplicateKeyError):
        return JSONResponse({"detail": "The request conflicts with existing data"}, status_code=409)

    @app.exception_handler(PyMongoError)
    async def database_error(_: Request, exc: PyMongoError):
        logger.error("Database error: %s", exc)
        return JSONResponse({"detail": "Database unavailable, please try again"}, status_code=503)

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception):
        logger.exception("Unhandled error", exc_info=exc)
        return JSONResponse({"detail": "Internal server error"}, status_code=500)
