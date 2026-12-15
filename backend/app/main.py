from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, admin_ai, admin_ops, admin_plants, auth, auth_2fa, favorites, health, identify, plants, reports
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="GreenLens DZ API",
        version="0.1.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,
    )

    @app.get("/", tags=["health"])
    def root() -> dict[str, str]:
        """Point d'entrée public : confirme que l'API est démarrée."""
        return {
            "service": "GreenLens DZ API",
            "status": "ok",
            "health": "/api/v1/health",
            "readiness": "/api/v1/health/ready",
        }

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    # Séparation future : /api/v1 (utilisateur) et /api/v1/admin (administration, RBAC serveur).
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(auth_2fa.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1")
    app.include_router(admin_plants.router, prefix="/api/v1")
    app.include_router(plants.map_router, prefix="/api/v1")
    app.include_router(plants.router, prefix="/api/v1")
    app.include_router(favorites.router, prefix="/api/v1")
    app.include_router(identify.router, prefix="/api/v1")
    app.include_router(reports.router, prefix="/api/v1")
    app.include_router(admin_ai.router, prefix="/api/v1")
    app.include_router(admin_ops.router, prefix="/api/v1")
    return app


app = create_app()
