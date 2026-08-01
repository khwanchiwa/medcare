from urllib.parse import urlencode

from fastapi import APIRouter, Header, HTTPException, Query, Request
from fastapi.responses import RedirectResponse

from app.api.deps import AdminClient, CurrentUser
from app.core.config import settings
from app.database.supabase import fetch_one_or_none
from app.schemas.common import Message
from app.schemas.line import LineAuthorization, LineConnectionStatus
from app.services import line_authentication, line_messaging

router = APIRouter()


@router.get("/status", response_model=LineConnectionStatus)
def connection_status(admin: AdminClient, current_user: CurrentUser):
    row = fetch_one_or_none(
        admin.table("line_connections").select("*").eq("user_id", current_user.id)
    )
    connected = bool(row and row["status"] == "connected")
    return LineConnectionStatus(
        configured=line_authentication.configured() and line_messaging.configured(),
        connected=connected,
        display_name=row.get("display_name") if connected else None,
        picture_url=row.get("picture_url") if connected else None,
        connected_at=row.get("connected_at") if connected else None,
    )


@router.post("/connect", response_model=LineAuthorization)
def connect(admin: AdminClient, current_user: CurrentUser):
    return_path = (
        "/caregiver/profile"
        if current_user.role.value == "CAREGIVER"
        else "/patient/profile"
    )
    return LineAuthorization(
        authorization_url=line_authentication.create_authorization_url(
            admin, current_user.id, return_path
        )
    )


@router.get("/callback", include_in_schema=False)
def callback(
    admin: AdminClient,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    destination = f"{settings.frontend_url.rstrip('/')}/patient/profile"
    if error or not code or not state:
        return RedirectResponse(f"{destination}?{urlencode({'line_error': 'ยกเลิกหรือเชื่อมต่อ LINE ไม่สำเร็จ'})}")
    try:
        user_id, return_path = line_authentication.consume_state(admin, state)
        destination = f"{settings.frontend_url.rstrip('/')}{return_path}"
        profile = line_authentication.exchange_code(code)
        line_authentication.save_connection(admin, user_id, profile)
    except HTTPException as exc:
        return RedirectResponse(f"{destination}?{urlencode({'line_error': str(exc.detail)})}")
    return RedirectResponse(f"{destination}?line_connected=1")


@router.delete("/connection", response_model=Message)
def disconnect(admin: AdminClient, current_user: CurrentUser):
    admin.table("line_connections").delete().eq("user_id", current_user.id).execute()
    return Message(message="ยกเลิกการเชื่อมต่อ LINE แล้ว")


@router.post("/webhook", include_in_schema=False)
async def webhook(
    request: Request,
    admin: AdminClient,
    x_line_signature: str | None = Header(default=None),
):
    body = await request.body()
    if not line_messaging.verify_webhook_signature(body, x_line_signature):
        raise HTTPException(status_code=401, detail="Invalid LINE signature")
    payload = await request.json()
    for event in payload.get("events", []):
        source = event.get("source", {})
        line_user_id = source.get("userId")
        if not line_user_id:
            continue
        if event.get("type") == "unfollow":
            admin.table("line_connections").update({"status": "unfollowed"}).eq("line_user_id", line_user_id).execute()
        elif event.get("type") == "follow":
            admin.table("line_connections").update({"status": "connected"}).eq("line_user_id", line_user_id).execute()
    return {"ok": True}
