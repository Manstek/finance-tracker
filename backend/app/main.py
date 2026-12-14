"""Точка входа FastAPI."""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.categories import router as categories_router
from app.api.statistics import router as statistics_router
from app.api.operations import router as operations_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.db import get_db

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0")

# Единый формат ошибок {"detail": "понятное сообщение"} (FR-12)
register_error_handlers(app)

# Фронтенд (задача #7) работает с localhost:5500 и ходит в API напрямую из браузера
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_prefix = "/api/v1"
app.include_router(auth_router, prefix=api_prefix)
app.include_router(categories_router, prefix=api_prefix)
app.include_router(statistics_router, prefix=api_prefix)
app.include_router(operations_router, prefix=api_prefix)
app.include_router(admin_router, prefix=api_prefix)


@app.middleware("http")
async def security_headers(request, call_next):
    """Базовые защитные заголовки ответов API (NFR-2, задача #27).

    API отдаёт только JSON; nosniff запрещает браузеру «догадываться» о типе
    содержимого, DENY — встраивание страниц API в iframe.
    """
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health() -> dict[str, str]:
    """Проверка живости сервиса."""
    return {"status": "ok"}


@app.get("/ready")
def ready(db: Session = Depends(get_db)):
    """Готовность API обслуживать запросы к базе данных."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(status_code=503, content={"detail": "База данных недоступна"})
    return {"status": "ready"}
