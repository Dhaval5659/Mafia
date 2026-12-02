"""
Email delivery module for Party & Mafia Game Manager.

Handles Gmail SMTP connection (smtp.gmail.com:587 TLS), HTML + plain-text
email construction, batch delivery with zero delay, and single-email retries.

STRICT PRIVACY / SECURITY ENFORCEMENT:
- Under NO circumstance should role, location, or word data be included in
  server logs, print statements, or error messages.
- If an email send fails, log only the recipient email address and the error.
"""

import html
import logging
import os
import smtplib
import socket
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from typing import Any, Callable, Dict, List, Optional, Tuple

from games import mafia as mafia_game

logger = logging.getLogger("PartyMafiaMailer")

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_TIMEOUT = 15  # seconds

# Re-export for convenience / backward compatibility with existing tests
ROLE_DESCRIPTIONS = mafia_game.ROLE_DESCRIPTIONS


def get_smtp_credentials() -> Tuple[str, str, bool]:
    """
    Retrieve Gmail SMTP credentials from environment.
    Returns (gmail_address, app_password, is_mock_mode).
    """
    address = os.getenv("GMAIL_ADDRESS", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()

    mock_env = os.getenv("MOCK_EMAIL_SENDING", "").lower().strip()
    is_mock = mock_env in ("true", "1", "yes") or password.lower() in ("mock", "test")

    return address, password, is_mock


def create_role_email(
    sender_email: str,
    recipient_name: str,
    recipient_email: str,
    role: str,
    fellow_mafia: Optional[List[str]] = None,
) -> MIMEMultipart:
    """
    Construct a multipart MIME email (HTML + Plaintext fallback) for Mafia.
    Uses the discreet, mobile-safe template from games.mafia.
    """
    assignment = {
        "player_name": recipient_name,
        "player_email": recipient_email,
        "role": role,
        "fellow_mafia": fellow_mafia,
    }
    subject, text_content = mafia_game.build_email(assignment)
    html_content = mafia_game.build_email_html(assignment)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr(("Party & Mafia Game Manager", sender_email))
    msg["To"] = formataddr((recipient_name, recipient_email))
    msg.attach(MIMEText(text_content, "plain", "utf-8"))
    msg.attach(MIMEText(html_content, "html", "utf-8"))
    return msg


def _format_html_email(subject: str, plain_body: str) -> str:
    """Format plain-text game secrets (Spyfall / Undercover) into a clean HTML email."""
    escaped_body = html.escape(plain_body)
    formatted_html = ""
    lines = escaped_body.split("\n")
    in_box = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("==="):
            in_box = not in_box
            if in_box:
                formatted_html += (
                    '<div style="background-color: #f8fafc; border: 1px solid #cbd5e1; '
                    'border-radius: 8px; padding: 14px 18px; margin: 16px 0; text-align: center;">'
                )
            else:
                formatted_html += "</div>"
            continue

        if stripped.startswith("***") and stripped.endswith("***"):
            secret_content = stripped.replace("***", "").strip()
            formatted_html += (
                f'<div style="font-size: 20px; font-weight: 800; color: #0f172a; '
                f'letter-spacing: 0.8px; margin: 6px 0;">{secret_content}</div>'
            )
            continue

        if stripped.startswith("Keep this secret"):
            formatted_html += (
                f'<div style="margin-top: 22px; padding-top: 12px; border-top: 1px solid #e2e8f0; '
                f'font-weight: 700; color: #b45309; font-size: 13px;">&#128274; {stripped}</div>'
            )
            continue

        if in_box and stripped:
            formatted_html += (
                f'<div style="font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase;">'
                f'{stripped}</div>'
            )
        elif stripped:
            formatted_html += f'<p style="margin: 8px 0; line-height: 1.5; color: #334155;">{stripped}</p>'
        else:
            formatted_html += '<div style="height: 8px;"></div>'

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(subject)}</title>
</head>
<body style="margin: 0; padding: 20px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #0f172a; color: #1e293b;">
  <div style="max-width: 540px; margin: 0 auto; background: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0; overflow: hidden;">
    <div style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); padding: 18px 24px; color: #ffffff;">
      <h2 style="margin: 0; font-size: 18px; font-weight: 700; letter-spacing: 0.5px;">Party &amp; Mafia Game Manager</h2>
    </div>
    <div style="padding: 24px;">
      {formatted_html}
    </div>
  </div>
</body>
</html>"""


def create_smtp_session(gmail_address: str, app_password: str) -> smtplib.SMTP:
    """
    Establish an authenticated TLS connection to smtp.gmail.com.
    Raises clear, informative exceptions on failure.
    """
    clean_address = (gmail_address or "").strip()
    clean_password = (app_password or "").replace(" ", "").strip()

    if not clean_address or not clean_password:
        raise ValueError("GMAIL_ADDRESS or GMAIL_APP_PASSWORD is not set in .env")

    try:
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(clean_address, clean_password)
        return server
    except smtplib.SMTPAuthenticationError as e:
        raise ConnectionError(
            "Gmail authentication failed. Verify that GMAIL_ADDRESS is correct and you are using "
            "a 16-character Google App Password (not your normal Google account password). "
            "Ensure 2-Step Verification is enabled on your Google account."
        ) from e
    except socket.gaierror as e:
        raise ConnectionError(
            "Network error: Unable to resolve 'smtp.gmail.com'. Please check your internet connection."
        ) from e
    except (socket.timeout, TimeoutError) as e:
        raise ConnectionError(
            "Connection timed out while contacting smtp.gmail.com. Please check your firewall or internet."
        ) from e
    except Exception as e:
        raise ConnectionError(f"SMTP error: {str(e)}") from e


def test_smtp_connection(gmail_address: str, app_password: str) -> Tuple[bool, str]:
    """
    Test Gmail SMTP credentials and connectivity.
    Returns (success: bool, message: str).
    """
    try:
        server = create_smtp_session(gmail_address, app_password)
        server.quit()
        return True, "SMTP connection and credentials verified successfully."
    except Exception as e:
        return False, str(e)


def send_single_email(
    to_name: str,
    to_email: str,
    subject: str,
    body_text: str,
    html_body: Optional[str] = None,
    server: Optional[smtplib.SMTP] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Send a single email via Gmail SMTP.
    Returns (success: bool, error_message: str | None).
    Strictly never logs secrets.
    """
    gmail_address, app_password, is_mock = get_smtp_credentials()

    if is_mock:
        logger.info("[Emailer Mock] Simulated email sent to %s", to_email)
        return True, None

    if not gmail_address or not app_password:
        err = "GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be configured in your .env file."
        logger.error("Failed sending email to %s: %s", to_email, err)
        return False, err

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr(("Party & Mafia Game Manager", gmail_address))
    msg["To"] = formataddr((to_name, to_email))

    msg.attach(MIMEText(body_text, "plain", "utf-8"))
    final_html = html_body if html_body is not None else _format_html_email(subject, body_text)
    msg.attach(MIMEText(final_html, "html", "utf-8"))

    should_close = False
    smtp_conn = server

    try:
        if smtp_conn is None:
            should_close = True
            smtp_conn = create_smtp_session(gmail_address, app_password)

        smtp_conn.send_message(msg)
        logger.info("Email delivered to %s", to_email)
        return True, None
    except Exception as e:
        logger.error("Failed sending email to %s: %s", to_email, str(e))
        return False, str(e)
    finally:
        if should_close and smtp_conn:
            try:
                smtp_conn.quit()
            except Exception:
                pass


def send_batch_emails(
    assignments: List[Dict[str, Any]],
    build_email_func: Callable[[Dict[str, Any]], Tuple[str, str]],
    build_html_func: Optional[Callable[[Dict[str, Any]], str]] = None,
) -> Dict[Any, Dict[str, Any]]:
    """
    Send emails to all assigned players one after another with NO delay.
    Returns delivery status dict keyed by player_id.
    NEVER includes any role, location, or secret word in results.
    """
    results: Dict[Any, Dict[str, Any]] = {}
    gmail_address, app_password, is_mock = get_smtp_credentials()

    if is_mock:
        for a in assignments:
            pid = a["player_id"]
            results[pid] = {
                "player_id": pid,
                "name": a["player_name"],
                "email": a["player_email"],
                "status": "sent",
                "error": None,
            }
        return results

    if not gmail_address or not app_password:
        err = "GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be configured in your .env file."
        for a in assignments:
            pid = a["player_id"]
            results[pid] = {
                "player_id": pid,
                "name": a["player_name"],
                "email": a["player_email"],
                "status": "failed",
                "error": err,
            }
        return results

    smtp_conn = None
    connection_err = None
    try:
        smtp_conn = create_smtp_session(gmail_address, app_password)
    except Exception as e:
        connection_err = str(e)
        logger.error("Failed to connect to Gmail SMTP: %s", connection_err)

    if smtp_conn is None:
        for a in assignments:
            pid = a["player_id"]
            results[pid] = {
                "player_id": pid,
                "name": a["player_name"],
                "email": a["player_email"],
                "status": "failed",
                "error": connection_err or "SMTP connection failed.",
            }
        return results

    for a in assignments:
        pid = a["player_id"]
        to_name = a["player_name"]
        to_email = a["player_email"]
        subject, body = build_email_func(a)
        html_body = build_html_func(a) if build_html_func else None

        success, error_msg = send_single_email(
            to_name=to_name,
            to_email=to_email,
            subject=subject,
            body_text=body,
            html_body=html_body,
            server=smtp_conn,
        )

        # If pooled connection dropped mid-batch, reconnect once for this email
        if not success and error_msg and "authentication failed" not in error_msg.lower():
            try:
                smtp_conn.noop()
            except Exception:
                success, error_msg = send_single_email(
                    to_name=to_name,
                    to_email=to_email,
                    subject=subject,
                    body_text=body,
                    html_body=html_body,
                    server=None,
                )

        results[pid] = {
            "player_id": pid,
            "name": to_name,
            "email": to_email,
            "status": "sent" if success else "failed",
            "error": error_msg,
        }

    try:
        smtp_conn.quit()
    except Exception:
        pass

    return results
