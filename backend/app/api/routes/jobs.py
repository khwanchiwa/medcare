import hmac

from fastapi import APIRouter, Header, HTTPException

from app.api.deps import AdminClient
from app.core.config import settings
from app.services.line_scheduler import enqueue_scheduled_reminders

router = APIRouter()


@router.post("/notifications/run")
def run_notifications(
    admin: AdminClient,
    authorization: str | None = Header(default=None),
):
    expected = f"Bearer {settings.scheduler_secret}"
    if not settings.scheduler_secret or not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid scheduler credential")
    return enqueue_scheduled_reminders(admin)
