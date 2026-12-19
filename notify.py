import os
import smtplib
import ssl
from email.message import EmailMessage

SMTP_TIMEOUT = 10

def send_email(subject, body):
    """Send a plain-text email; return True on success or False on failure."""
    required = (
        "SMTP_HOST",
        "SMTP_USERNAME",
        "SMTP_PASSWORD",
        "ALERT_EMAIL_FROM",
        "ALERT_EMAIL_TO",
    )
    config = {name: os.environ.get(name) for name in required}
    missing = [name for name, value in config.items() if not value]
    if missing:
        print(f"[FAIL] Email configuration missing: {', '.join(missing)}")
        return False

    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        print("[FAIL] SMTP_PORT must be an integer between 1 and 65535.")
        return False

    try:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = config["ALERT_EMAIL_FROM"]
        message["To"] = config["ALERT_EMAIL_TO"]
        message.set_content(body)
    except ValueError:
        print("[FAIL] Invalid email headers or message content.")
        return False

    try:
        with smtplib.SMTP(config["SMTP_HOST"], port, timeout=SMTP_TIMEOUT) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(config["SMTP_USERNAME"], config["SMTP_PASSWORD"])
            smtp.send_message(message)
    except smtplib.SMTPAuthenticationError:
        print("[FAIL] SMTP authentication failed. Check the SMTP credentials.")
        return False
    except smtplib.SMTPNotSupportedError:
        print("[FAIL] The SMTP server does not support required STARTTLS or authentication.")
        return False
    except smtplib.SMTPException:
        print("[FAIL] SMTP error while sending email. Check server and sender/recipient settings.")
        return False
    except OSError:
        print("[FAIL] Could not connect securely to SMTP, or the connection failed or timed out.")
        return False

    return True
