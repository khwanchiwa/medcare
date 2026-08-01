import base64
import hashlib
import hmac

import httpx
from fastapi import HTTPException

from app.core.config import settings

PUSH_URL = "https://api.line.me/v2/bot/message/push"


def configured() -> bool:
    return bool(settings.line_messaging_channel_access_token and settings.line_messaging_channel_secret)


def verify_webhook_signature(body: bytes, signature: str | None) -> bool:
    if not signature or not settings.line_messaging_channel_secret:
        return False
    digest = hmac.new(
        settings.line_messaging_channel_secret.encode("utf-8"), body, hashlib.sha256
    ).digest()
    expected = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(expected, signature)


def push_text(line_user_id: str, message: str) -> None:
    if not configured():
        raise HTTPException(status_code=503, detail="ยังไม่ได้ตั้งค่า LINE Messaging API")
    try:
        response = httpx.post(
            PUSH_URL,
            headers={
                "Authorization": f"Bearer {settings.line_messaging_channel_access_token}",
                "Content-Type": "application/json",
            },
            json={"to": line_user_id, "messages": [{"type": "text", "text": message[:5000]}]},
            timeout=15,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="ส่งข้อความผ่าน LINE ไม่สำเร็จ") from exc
