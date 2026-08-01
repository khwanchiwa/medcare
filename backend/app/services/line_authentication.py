import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException
from supabase import Client

from app.core.config import settings
from app.database.supabase import fetch_one_or_none

AUTHORIZE_URL = "https://access.line.me/oauth2/v2.1/authorize"
TOKEN_URL = "https://api.line.me/oauth2/v2.1/token"
VERIFY_ID_TOKEN_URL = "https://api.line.me/oauth2/v2.1/verify"
PROFILE_URL = "https://api.line.me/v2/profile"


def configured() -> bool:
    return all((settings.line_login_channel_id, settings.line_login_channel_secret, settings.line_redirect_uri))


def _state_hash(state: str) -> str:
    return hashlib.sha256(state.encode("utf-8")).hexdigest()


def create_authorization_url(admin: Client, user_id: str, return_path: str) -> str:
    if not configured():
        raise HTTPException(status_code=503, detail="ยังไม่ได้ตั้งค่า LINE Login")
    state = secrets.token_urlsafe(32)
    admin.table("line_oauth_states").insert({
        "state_hash": _state_hash(state),
        "user_id": user_id,
        "return_path": return_path,
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
    }).execute()
    query = urlencode({
        "response_type": "code",
        "client_id": settings.line_login_channel_id,
        "redirect_uri": settings.line_redirect_uri,
        "state": state,
        "scope": "openid profile",
        "bot_prompt": "aggressive",
    })
    return f"{AUTHORIZE_URL}?{query}"


def consume_state(admin: Client, state: str) -> tuple[str, str]:
    hashed = _state_hash(state)
    row = fetch_one_or_none(
        admin.table("line_oauth_states").select("*").eq("state_hash", hashed)
    )
    admin.table("line_oauth_states").delete().eq("state_hash", hashed).execute()
    if not row or datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="LINE Login state ไม่ถูกต้องหรือหมดอายุ")
    return str(row["user_id"]), str(row["return_path"])


def exchange_code(code: str) -> dict:
    try:
        response = httpx.post(TOKEN_URL, data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.line_redirect_uri,
            "client_id": settings.line_login_channel_id,
            "client_secret": settings.line_login_channel_secret,
        }, timeout=15)
        response.raise_for_status()
        token = response.json()
        verification = httpx.post(VERIFY_ID_TOKEN_URL, data={
            "id_token": token["id_token"],
            "client_id": settings.line_login_channel_id,
        }, timeout=15)
        verification.raise_for_status()
        claims = verification.json()
        profile_response = httpx.get(
            PROFILE_URL,
            headers={"Authorization": f"Bearer {token['access_token']}"},
            timeout=15,
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="ไม่สามารถยืนยันตัวตนกับ LINE ได้") from exc
    if claims.get("sub") != profile.get("userId"):
        raise HTTPException(status_code=400, detail="ข้อมูลบัญชี LINE ไม่ตรงกัน")
    return profile


def save_connection(admin: Client, user_id: str, profile: dict) -> None:
    try:
        admin.table("line_connections").upsert({
            "user_id": user_id,
            "line_user_id": profile["userId"],
            "display_name": profile.get("displayName"),
            "picture_url": profile.get("pictureUrl"),
            "status": "connected",
            "connected_at": datetime.now(timezone.utc).isoformat(),
        }, on_conflict="user_id").execute()
    except Exception as exc:
        raise HTTPException(
            status_code=409,
            detail="บัญชี LINE นี้เชื่อมกับบัญชี MedCare อื่นอยู่แล้ว",
        ) from exc
