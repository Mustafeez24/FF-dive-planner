import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.config import Settings
from api.routes import activities, bookings, health, plans, settings as settings_routes, staff
from api.services.store import FilePlanStore, FileStaffStore
from planner.rules import load_rules

log = logging.getLogger("flyingfish.api")


def _error(status: int, message: str, problems: list[str] | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": {"message": message, "problems": problems or []}})


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="FlyingFish Daily Dive Planner API", version="0.1.0")
    app.state.settings = settings
    app.state.rules = load_rules(settings.rules_path)
    app.state.plans = FilePlanStore(settings.data_dir)
    app.state.staff = FileStaffStore(settings.data_dir)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
        allow_credentials=False,
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        problems = [f"{'.'.join(str(p) for p in e['loc'] if p not in ('body', 'query'))}: {e['msg']}"
                    for e in exc.errors()]
        return _error(422, "The request was not valid.", problems)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict) and "message" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
        return _error(exc.status_code, str(exc.detail))

    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception) -> JSONResponse:
        log.exception("Unhandled error", exc_info=exc)
        return _error(500, "Something went wrong on the server. Nothing was saved.")

    api = "/api"
    app.include_router(health.router, prefix=api)
    app.include_router(staff.router, prefix=api)
    app.include_router(bookings.router, prefix=api)
    app.include_router(plans.router, prefix=api)
    app.include_router(settings_routes.router, prefix=api)
    app.include_router(activities.router, prefix=api)
    return app


app = create_app()
