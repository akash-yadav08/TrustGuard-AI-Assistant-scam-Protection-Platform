"""Notification service. Currently: password-reset email via SMTP.

If SMTP is not configured the email is NOT sent. In development the reset link is
written to the log so the flow can be tested; in production nothing sensitive is logged.
"""
import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings

log = logging.getLogger(__name__)


def send_password_reset(email: str, token: str) -> None:
    s = get_settings()
    link = f"{s.frontend_url.rstrip('/')}/reset-password?token={token}"
    if not s.smtp_host:
        if s.is_production:
            log.error("SMTP is not configured; password reset email was not sent")
        else:
            log.warning("SMTP not configured. DEV ONLY reset link for %s: %s", email, link)
        return
    msg = EmailMessage()
    msg["Subject"] = "Reset your TrustGuard password"
    msg["From"] = s.smtp_from
    msg["To"] = email
    msg.set_content(
        f"Someone asked to reset your TrustGuard password.\n\nUse this link within "
        f"{s.reset_token_minutes} minutes:\n{link}\n\nIf this was not you, ignore this email."
    )
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if s.smtp_user and s.smtp_password:
                smtp.login(s.smtp_user, s.smtp_password)
            smtp.send_message(msg)
    except (smtplib.SMTPException, OSError):
        log.exception("Failed to send password reset email")
