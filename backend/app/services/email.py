import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from fastapi import HTTPException

from app.core.config import get_settings

log = logging.getLogger("greenlens.email")


class EmailSendError(Exception):
    pass


class EmailSender(Protocol):
    def send_otp(self, to: str, code: str, language: str) -> None: ...
    def send_lockout_notice(self, to: str, language: str) -> None: ...


_OTP = {
    "ar": ("رمز التحقق من GreenLens DZ", "رمز التحقق الخاص بك هو: {code}\nصالح لمدة 5 دقائق. لا تشاركه مع أحد."),
    "fr": ("Votre code GreenLens DZ", "Votre code de vérification : {code}\nValable 5 minutes. Ne le partagez avec personne."),
    "en": ("Your GreenLens DZ code", "Your verification code: {code}\nValid for 5 minutes. Do not share it with anyone."),
}
_LOCK = {
    "ar": ("تنبيه أمني — GreenLens DZ", "تم تقييد حسابك مؤقتًا بعد محاولات دخول فاشلة متعددة. إن لم تكن أنت، غيّر كلمة المرور."),
    "fr": ("Alerte de sécurité — GreenLens DZ", "Votre compte est temporairement restreint après plusieurs échecs de connexion. Si ce n'était pas vous, changez votre mot de passe."),
    "en": ("Security alert — GreenLens DZ", "Your account is temporarily restricted after several failed sign-ins. If this wasn't you, change your password."),
}


class SMTPEmailSender:
    def _send(self, to: str, subject: str, body: str) -> None:
        s = get_settings()
        msg = EmailMessage()
        msg["From"] = s.smtp_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body, charset="utf-8")
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as smtp:
                smtp.starttls()
                smtp.login(s.smtp_user, s.smtp_password.get_secret_value())
                smtp.send_message(msg)
        except Exception as exc:  # ne jamais journaliser le contenu (OTP)
            log.error("SMTP send failed: %s", type(exc).__name__)
            raise EmailSendError from exc

    def send_otp(self, to: str, code: str, language: str) -> None:
        subject, body = _OTP.get(language, _OTP["en"])
        self._send(to, subject, body.format(code=code))

    def send_lockout_notice(self, to: str, language: str) -> None:
        subject, body = _LOCK.get(language, _LOCK["en"])
        self._send(to, subject, body)


def get_email_sender() -> EmailSender:
    s = get_settings()
    if not (s.smtp_host and s.smtp_user and s.smtp_from):
        raise HTTPException(status_code=503, detail={"code": "email_not_configured"})
    return SMTPEmailSender()
