from __future__ import annotations

import random
import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from app.core.config import settings


class EmailDeliveryError(RuntimeError):
    """Erreur fonctionnelle levee lorsque le serveur SMTP ne peut pas envoyer un email."""


otp_storage: dict[str, dict[str, object]] = {}


def generate_otp() -> str:
    return f"{random.SystemRandom().randint(0, 999999):06d}"


def store_otp(key: str, otp: str) -> None:
    otp_storage[key.lower()] = {
        "otp": otp,
        "expiry": datetime.now() + timedelta(minutes=10),
    }


def verify_otp(key: str, code: str) -> bool:
    normalized_key = key.lower()
    row = otp_storage.get(normalized_key)
    if not row:
        return False

    expiry = row.get("expiry")
    if not isinstance(expiry, datetime) or datetime.now() > expiry:
        otp_storage.pop(normalized_key, None)
        return False

    return str(row.get("otp", "")) == str(code or "").strip()


def _mail_sender() -> str:
    return (settings.MAIL_FROM or settings.MAIL_USERNAME or "").strip()


def _mail_is_configured() -> bool:
    return bool(
        settings.MAIL_ENABLED
        and settings.MAIL_SERVER
        and settings.MAIL_PORT
        and settings.MAIL_USERNAME
        and settings.MAIL_PASSWORD
        and _mail_sender()
    )


def _layout(title: str, content: str) -> str:
    return f"""
    <!doctype html>
    <html lang="fr">
      <body style="margin:0;padding:0;background:#f3f6fb;font-family:Arial,sans-serif;color:#1a2b4a;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f3f6fb;padding:28px 12px;">
          <tr>
            <td align="center">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:580px;background:#ffffff;border-radius:18px;overflow:hidden;border:1px solid #e3e8f2;">
                <tr>
                  <td style="background:#1a2b4a;padding:24px 28px;color:#ffffff;">
                    <div style="font-size:12px;letter-spacing:1.8px;text-transform:uppercase;color:#f59e0b;font-weight:700;">MZ Logistic</div>
                    <h1 style="margin:8px 0 0;font-size:24px;line-height:1.25;">{escape(title)}</h1>
                  </td>
                </tr>
                <tr>
                  <td style="padding:28px;line-height:1.65;font-size:15px;">
                    {content}
                    <p style="margin:28px 0 0;color:#6b7280;font-size:12px;">Cet email a ete envoye automatiquement par MZ Logistic.</p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
        </table>
      </body>
    </html>
    """


def _send(to_email: str, subject: str, html: str) -> bool:
    recipient = str(to_email or "").strip()
    if not recipient:
        return False

    if not _mail_is_configured():
        print(
            "Email non envoye: configuration SMTP incomplete. "
            "Verifiez MAIL_ENABLED, MAIL_USERNAME, MAIL_PASSWORD et MAIL_FROM."
        )
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = _mail_sender()
    msg["To"] = recipient
    msg.attach(MIMEText(html, "html", "utf-8"))

    server = None
    try:
        if settings.MAIL_SSL_TLS:
            server = smtplib.SMTP_SSL(
                settings.MAIL_SERVER,
                settings.MAIL_PORT,
                timeout=20,
            )
        else:
            server = smtplib.SMTP(
                settings.MAIL_SERVER,
                settings.MAIL_PORT,
                timeout=20,
            )
            server.ehlo()
            if settings.MAIL_STARTTLS:
                server.starttls()
                server.ehlo()

        server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
        server.send_message(msg)
        print(f"Email envoye: {subject} -> {recipient}")
        return True
    except Exception as exc:
        print(f"Erreur SMTP vers {recipient}: {exc}")
        return False
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:
                pass


def send_password_reset_otp(email: str) -> str:
    normalized_email = email.lower().strip()
    otp = generate_otp()
    store_otp(normalized_email, otp)

    content = f"""
      <p>Bonjour,</p>
      <p>Une demande de reinitialisation du mot de passe a ete effectuee pour votre compte.</p>
      <div style="margin:22px 0;padding:18px;text-align:center;background:#fff7e6;border:1px solid #f6c667;border-radius:14px;">
        <div style="font-size:12px;color:#6b7280;text-transform:uppercase;letter-spacing:1px;">Code OTP</div>
        <div style="margin-top:8px;font-size:34px;font-weight:800;letter-spacing:8px;color:#1a2b4a;">{escape(otp)}</div>
      </div>
      <p>Ce code est valable pendant <strong>10 minutes</strong>. Ne le communiquez a personne.</p>
      <p style="color:#6b7280;">Si vous n'etes pas a l'origine de cette demande, ignorez cet email.</p>
    """

    sent = _send(
        normalized_email,
        "Code OTP de reinitialisation - MZ Logistic",
        _layout("Reinitialisation du mot de passe", content),
    )
    if not sent:
        otp_storage.pop(normalized_email, None)
        raise EmailDeliveryError(
            "Impossible d'envoyer le code OTP. Verifiez la configuration SMTP du serveur."
        )
    return otp


def send_shipper_approved_email(email: str, name: str | None = None) -> bool:
    safe_name = escape((name or "Expediteur").strip())
    login_url = f"{settings.FRONTEND_URL.rstrip('/')}/expediteur/login"
    content = f"""
      <p>Bonjour <strong>{safe_name}</strong>,</p>
      <p>Votre compte <strong>expediteur</strong> a ete accepte par l'administrateur MZ Logistic.</p>
      <p>Vous pouvez maintenant vous connecter et commencer a creer vos colis.</p>
      <p style="margin:24px 0;">
        <a href="{escape(login_url)}" style="display:inline-block;padding:12px 20px;background:#1a2b4a;color:#ffffff;text-decoration:none;border-radius:10px;font-weight:700;">Se connecter</a>
      </p>
    """
    return _send(
        email,
        "Compte expediteur accepte - MZ Logistic",
        _layout("Votre compte est accepte", content),
    )


def send_courier_approved_email(email: str, name: str | None = None) -> bool:
    safe_name = escape((name or "Livreur").strip())
    content = f"""
      <p>Bonjour <strong>{safe_name}</strong>,</p>
      <p>Votre compte <strong>livreur</strong> a ete accepte par l'administrateur MZ Logistic.</p>
      <p>Vous pouvez maintenant ouvrir l'application MZ Livreur et vous connecter avec votre email et votre mot de passe.</p>
      <div style="margin:22px 0;padding:16px;background:#eef4ff;border:1px solid #cad9f5;border-radius:12px;">
        Votre region, votre depot, votre jour de repos et la date de fin de votre contrat sont visibles dans votre profil.
      </div>
    """
    return _send(
        email,
        "Compte livreur accepte - MZ Logistic",
        _layout("Votre compte livreur est accepte", content),
    )
