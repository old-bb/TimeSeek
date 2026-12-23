# -*- coding: utf-8 -*-
"""FastAPI application factory: API + built Vue SPA hosting.

Run:  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import traceback
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api.routes import make_router
from .config import Settings, load_settings
from .container import ServiceContainer
from .errors import AppError


@asynccontextmanager
async def _lifespan(app: FastAPI):
    container: ServiceContainer = app.state.container
    container.start()
    try:
        yield
    finally:
        container.stop()


def _friendly_validation_message(exc: RequestValidationError) -> str:
    errors = exc.errors() or []
    if not errors:
        return "请求参数不合法"
    first = errors[0]
    loc = [str(x) for x in (first.get("loc") or []) if x not in ("body", "query", "path", "header")]
    field = ".".join(loc) or "参数"
    msg = str(first.get("msg") or "格式不正确")
    mapping = {
        "Field required": "缺少必填字段",
        "String should match pattern": "格式不正确",
        "Input should be": "取值不合法",
        "Value error": "",
    }
    for k, v in mapping.items():
        if msg.startswith(k):
            msg = v or msg
            break
    return f"请求参数不合法（{field}）：{msg}"


def create_app(settings: Settings | None = None, *, run_worker: bool = True) -> FastAPI:
    settings = settings or load_settings()
    container = ServiceContainer(settings, run_worker=run_worker)

    app = FastAPI(
        title="TimeSeek 知识时光机",
        description="基于多模态语义融合的长视频知识定位与智能追溯系统",
        version=settings.version,
        lifespan=_lifespan,
    )
    app.state.container = container
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8000"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---------------- error handlers ----------------
    @app.exception_handler(AppError)
    async def _app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=exc.as_dict())

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"code": "VALIDATION_ERROR", "message": _friendly_validation_message(exc), "retryable": False},
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if request.url.path.startswith("/api"):
            codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "FILE_TOO_LARGE"}
            return JSONResponse(
                status_code=exc.status_code,
                content={"code": codes.get(exc.status_code, "HTTP_ERROR"), "message": str(exc.detail), "retryable": False},
            )
        return JSONResponse(status_code=exc.status_code, content={"code": "HTTP_ERROR", "message": str(exc.detail), "retryable": False})

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        tb = traceback.format_exc()
        try:
            with (settings.logs_path / "http_errors.log").open("a", encoding="utf-8") as f:
                f.write(f"[{request.method} {request.url.path}] {type(exc).__name__}: {exc}\n{tb}\n")
        except OSError:
            pass
        return JSONResponse(
            status_code=500,
            content={"code": "INTERNAL_ERROR", "message": f"服务器内部错误：{type(exc).__name__}", "retryable": True},
        )

    app.include_router(make_router(container), prefix="/api")

    # ---------------- built frontend (SPA) ----------------
    dist = settings.web_dist_path
    index = dist / "index.html"
    assets = dist / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):  # noqa: ANN202
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"code": "NOT_FOUND", "message": "接口不存在", "retryable": False})
        if index.exists():
            if full_path:
                candidate = (dist / full_path).resolve()
                try:
                    candidate.relative_to(dist.resolve())
                except ValueError:
                    candidate = index
                if candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(index, media_type="text/html; charset=utf-8")
        return JSONResponse(
            status_code=200,
            content={
                "service": "TimeSeek",
                "message": "前端构建产物不存在，请先运行 npm --prefix web run build；API 文档见 /docs",
                "health": "/api/health",
            },
        )

    return app


app = create_app()
