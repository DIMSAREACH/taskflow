import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings, get_settings

logger = logging.getLogger("taskflow.email")


class EmailSender(Protocol):
    """Provider-agnostic transactional email delivery boundary (DEC-017)."""

    def send_email(self, *, to_email: str, subject: str, text_body: str) -> None: ...


class ConsoleEmailSender:
    """Local development email adapter logging safe metadata without leaking tokens in prod."""

    def __init__(self, *, environment: str) -> None:
        self._environment = environment

    def send_email(self, *, to_email: str, subject: str, text_body: str) -> None:
        extra: dict[str, str] = {"recipient": to_email, "subject": subject}
        if self._environment == "development":
            extra["preview"] = text_body
        logger.info("Transactional email dispatched (console adapter)", extra=extra)


class SmtpEmailSender:
    """SMTP email delivery adapter configured via Settings."""

    def __init__(self, settings: Settings) -> None:
        if not settings.smtp_host:
            raise ValueError("SMTP_HOST is required for SmtpEmailSender.")
        self._host = settings.smtp_host
        self._port = settings.smtp_port
        self._username = settings.smtp_username
        self._password = (
            settings.smtp_password.get_secret_value()
            if settings.smtp_password is not None
            else None
        )
        self._from_email = settings.email_from

    def send_email(self, *, to_email: str, subject: str, text_body: str) -> None:
        message = EmailMessage()
        message["From"] = self._from_email
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(text_body)

        with smtplib.SMTP(self._host, self._port, timeout=10) as smtp:
            smtp.ehlo()
            if smtp.has_extn("starttls"):
                smtp.starttls()
                smtp.ehlo()
            if self._username and self._password:
                smtp.login(self._username, self._password)
            smtp.send_message(message)


def get_email_sender() -> EmailSender:
    """FastAPI dependency returning the configured EmailSender adapter."""
    settings = get_settings()
    if settings.email_provider == "smtp":
        return SmtpEmailSender(settings)
    return ConsoleEmailSender(environment=settings.environment)
