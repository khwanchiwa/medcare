import base64
import hashlib
import hmac

from app.core.config import settings
from app.services import line_authentication, line_messaging


def test_line_login_authorization_uses_state_and_openid(monkeypatch):
    monkeypatch.setattr(settings, "line_login_channel_id", "123456")
    monkeypatch.setattr(settings, "line_login_channel_secret", "login-secret")
    monkeypatch.setattr(settings, "line_redirect_uri", "https://api.example.com/api/v1/line/callback")

    inserted = []

    class Query:
        def insert(self, value):
            inserted.append(value)
            return self

        def execute(self):
            return None

    class Client:
        def table(self, name):
            assert name == "line_oauth_states"
            return Query()

    url = line_authentication.create_authorization_url(
        Client(), "user-1", "/patient/profile"
    )
    assert url.startswith("https://access.line.me/oauth2/v2.1/authorize?")
    assert "scope=openid+profile" in url
    assert "bot_prompt=aggressive" in url
    assert inserted[0]["user_id"] == "user-1"
    assert inserted[0]["return_path"] == "/patient/profile"
    assert "state_hash" in inserted[0]


def test_line_webhook_signature_is_verified(monkeypatch):
    secret = "messaging-secret"
    body = b'{"events":[]}'
    signature = base64.b64encode(
        hmac.new(secret.encode(), body, hashlib.sha256).digest()
    ).decode()
    monkeypatch.setattr(settings, "line_messaging_channel_secret", secret)
    assert line_messaging.verify_webhook_signature(body, signature)
    assert not line_messaging.verify_webhook_signature(body + b"x", signature)
