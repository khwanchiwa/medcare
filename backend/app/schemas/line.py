from datetime import datetime

from pydantic import BaseModel


class LineConnectionStatus(BaseModel):
    configured: bool
    connected: bool
    display_name: str | None = None
    picture_url: str | None = None
    connected_at: datetime | None = None
    requires_friendship: bool = True


class LineAuthorization(BaseModel):
    authorization_url: str
