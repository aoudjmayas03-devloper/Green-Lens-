from fastapi import APIRouter, Depends

from app.api.deps import AuthContext, require_admin

router = APIRouter(prefix="/admin", tags=["admin"])

# Toute route admin passe par require_admin (rôle + 2FA validé).


@router.get("/ping")
def admin_ping(ctx: AuthContext = Depends(require_admin)):  # noqa: B008
    return {"status": "ok", "role": ctx.user.role}
