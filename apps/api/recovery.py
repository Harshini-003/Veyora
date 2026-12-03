"""One-time password recovery with local and SMTP delivery providers."""
import json
import os
import secrets
import smtplib
import ssl
import time
from email.message import EmailMessage
from urllib.parse import urlencode

from sqlalchemy import delete
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, Integer, String

from storage import Base, ROOT


class PasswordReset(Base):
    __tablename__ = "password_resets"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    expires: Mapped[int] = mapped_column(Integer)


def create(db, user_id, digest):
    now = int(time.time())
    db.execute(delete(PasswordReset).where(PasswordReset.expires <= now))
    db.execute(delete(PasswordReset).where(PasswordReset.user == user_id))
    token = secrets.token_urlsafe(32)
    db.add(PasswordReset(id=digest(token), user=user_id, expires=now + 1800))
    return token


def send(email, token, production):
    origin = os.environ.get("VEYORA_PUBLIC_ORIGIN", "http://127.0.0.1:3000")
    url = origin.rstrip("/") + "/workspace?" + urlencode({"reset": token})
    if production or os.environ.get("VEYORA_SMTP_HOST"):
        host = os.environ["VEYORA_SMTP_HOST"]
        message = EmailMessage()
        message["From"] = os.environ["VEYORA_MAIL_FROM"]
        message["To"] = email
        message["Subject"] = "Reset your VEYORA password"
        message.set_content(f"Open this one-time link within 30 minutes: {url}")
        with smtplib.SMTP_SSL(host, int(os.environ.get("VEYORA_SMTP_PORT", "465")),
                              timeout=10, context=ssl.create_default_context()) as smtp:
            if os.environ.get("VEYORA_SMTP_USER"):
                smtp.login(os.environ["VEYORA_SMTP_USER"], os.environ["VEYORA_SMTP_PASSWORD"])
            smtp.send_message(message)
        return
    outbox = ROOT / "dev-mail"
    outbox.mkdir(exist_ok=True)
    with (outbox / f"{secrets.token_hex(16)}.json").open("x", encoding="utf-8") as message:
        json.dump({"recipient": email, "link": url}, message)
