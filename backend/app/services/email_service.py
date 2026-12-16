"""Email notification service — using smtplib."""

import smtplib
import html
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.utils.logger import logger
from app.config import RELAXED_ENVIRONMENTS, settings

# Bound every SMTP socket operation so a hung mail server cannot block the cron request.
SMTP_TIMEOUT_SECONDS = 10


def _redact_email(email: str) -> str:
    """Return a redacted email for safe logging, e.g. ***@***."""
    parts = email.split("@", 1)
    return "***@***" if len(parts) == 2 else "***"


def _send_email(to_email: str, subject: str, html_body: str) -> None:
    if not settings.SMTP_HOST or not settings.SMTP_PORT:
        logger.warning(
            "[EMAIL SKIP] SMTP not configured. Would have sent '%s' to %s",
            subject,
            _redact_email(to_email),
        )
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM_EMAIL
    msg["To"] = to_email

    msg.attach(MIMEText(html_body, "html"))

    try:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS)
        server.starttls()
        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        logger.info("[EMAIL SENT] %s -> %s", subject, _redact_email(to_email))
    except Exception:
        logger.error(
            "[EMAIL ERROR] Failed to send email to %s: SMTP_SEND_FAILURE", _redact_email(to_email)
        )


def send_welcome_email(email: str, name: str) -> None:
    subject = "Welcome to Youto!"
    safe_name = html.escape(name)
    html_body = f"""
    <html>
      <body>
        <h2>Welcome to Youto, {safe_name}!</h2>
        <p>We are excited to have you on board. Start turning your YouTube distractions into structured courses today.</p>
      </body>
    </html>
    """
    _send_email(email, subject, html_body)


def send_course_completed(email: str, course_title: str) -> None:
    subject = "Congratulations! Course Completed"
    safe_title = html.escape(course_title)
    html_body = f"""
    <html>
      <body>
        <h2>You did it!</h2>
        <p>You have successfully completed the course: <strong>{safe_title}</strong>.</p>
        <p>Keep up the great work and start your next learning journey!</p>
      </body>
    </html>
    """
    _send_email(email, subject, html_body)


def send_overdue_email(email: str, course_title: str) -> None:
    subject = "Reminder: Your Youto course is overdue!"
    safe_title = html.escape(course_title)
    html_body = f"""
    <html>
      <body>
        <h2>Course Overdue Reminder</h2>
        <p>Hey there, just a quick reminder that your course <strong>{safe_title}</strong> is overdue.</p>
        <p>Log in to Youto to get back on track and finish what you started!</p>
      </body>
    </html>
    """
    _send_email(email, subject, html_body)


# ── Account emails (verification, password reset) ───────────────────────────


def _log_link_for_dev(purpose: str, link: str) -> None:
    """Log an account link so developers can test without SMTP; never in production."""
    if settings.APP_ENV.lower() in RELAXED_ENVIRONMENTS:
        logger.info("[EMAIL DEV LINK] %s: %s", purpose, link)


def _branded_email(heading: str, paragraphs: list[str], button_text: str, link: str) -> str:
    """Simple inline-styled HTML in the Youto look. ``paragraphs`` must already be escaped."""
    safe_link = html.escape(link, quote=True)
    body = "".join(
        f'<p style="margin:0 0 16px;font-size:16px;line-height:1.5;">{p}</p>' for p in paragraphs
    )
    return f"""
    <html>
      <body style="margin:0;padding:24px;background:#f3efe4;font-family:Arial,sans-serif;color:#1a1a1a;">
        <div style="max-width:520px;margin:0 auto;background:#ffffff;border:3px solid #1a1a1a;box-shadow:6px 6px 0 #1a1a1a;padding:28px;">
          <h2 style="margin:0 0 16px;font-size:24px;">{html.escape(heading)}</h2>
          {body}
          <p style="margin:24px 0;">
            <a href="{safe_link}" style="display:inline-block;background:#8fbcff;color:#1a1a1a;border:3px solid #1a1a1a;box-shadow:4px 4px 0 #1a1a1a;padding:12px 20px;font-weight:bold;text-decoration:none;">{html.escape(button_text)}</a>
          </p>
          <p style="margin:0;font-size:13px;line-height:1.5;color:#555555;">If the button doesn't work, copy this link into your browser:<br>{safe_link}</p>
        </div>
      </body>
    </html>
    """


def send_verification_email(email: str, name: str, link: str) -> None:
    _log_link_for_dev("verify email", link)
    greeting = f"Hi {html.escape(name)}," if name else "Hi,"
    html_body = _branded_email(
        "Verify your email",
        [
            greeting,
            "Confirm your email address to finish creating your Youto account. "
            "This link expires in 24 hours.",
            "If you didn't sign up for Youto, ignore this email and don't click the link.",
        ],
        "Verify email",
        link,
    )
    _send_email(email, "Verify your Youto email", html_body)


def send_password_reset_email(email: str, link: str) -> None:
    _log_link_for_dev("reset password", link)
    html_body = _branded_email(
        "Reset your password",
        [
            "Someone (hopefully you) asked to reset the password for your Youto account.",
            "This link expires in 30 minutes and works once. "
            "If you didn't ask for it, you can ignore this email.",
        ],
        "Choose a new password",
        link,
    )
    _send_email(email, "Reset your Youto password", html_body)


def send_account_exists_email(email: str, link_to_login_and_reset: str) -> None:
    _log_link_for_dev("account exists", link_to_login_and_reset)
    html_body = _branded_email(
        "You already have an account",
        [
            "Someone tried to sign up for Youto with this email, but you already have an account.",
            "Log in with your password or Google. Forgot your password? Use "
            "&ldquo;Forgot password?&rdquo; on the login page to reset it.",
            "If this wasn't you, no action is needed.",
        ],
        "Go to log in",
        link_to_login_and_reset,
    )
    _send_email(email, "You already have a Youto account", html_body)
