"""SMTP & Testing Outbox Mailer (Flask-Mail parity)."""
from __future__ import annotations

import smtplib
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Any


@dataclass
class Message:
    subject: str
    recipients: list[str]
    body: str = ""
    html: str | None = None
    sender: str = "noreply@velox.local"
    cc: list[str] = field(default_factory=list)


class Mail:
    def __init__(self, app: Any = None, *, host: str = "localhost", port: int = 25, username: str = "", password: str = "", use_tls: bool = False, suppress_send: bool = False):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.use_tls = use_tls
        self.suppress_send = suppress_send
        self.outbox: list[Message] = []
        if app is not None:
            app.extensions["mail"] = self

    def send(self, msg: Message) -> None:
        self.outbox.append(msg)
        if self.suppress_send:
            return
        em = EmailMessage()
        em["Subject"] = msg.subject
        em["From"] = msg.sender
        em["To"] = ", ".join(msg.recipients)
        if msg.cc:
            em["Cc"] = ", ".join(msg.cc)
        em.set_content(msg.body)
        if msg.html:
            em.add_alternative(msg.html, subtype="html")
        with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
            if self.use_tls:
                smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(em)
