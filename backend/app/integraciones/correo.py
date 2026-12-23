"""Envío de la boleta por email (SMTP). Sin servidor SMTP configurado => SIMULADO."""

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from app.config import settings
from app.integraciones.blueline import ErrorIntegracion


def simulado() -> bool:
    return not settings.smtp_host


def conectar() -> smtplib.SMTP:
    """Punto único para abrir la conexión SMTP (las pruebas lo reemplazan)."""
    s = settings
    if s.smtp_seguridad == "ssl":
        return smtplib.SMTP_SSL(
            s.smtp_host, s.smtp_puerto, timeout=s.timeout_integraciones, context=ssl.create_default_context()
        )
    cli = smtplib.SMTP(s.smtp_host, s.smtp_puerto, timeout=s.timeout_integraciones)
    if s.smtp_seguridad == "starttls":
        cli.starttls(context=ssl.create_default_context())
    return cli


def enviar(destinatario: str, asunto: str, texto: str, adjunto: bytes, nombre_adjunto: str) -> str:
    s = settings
    msg = EmailMessage()
    msg["From"] = formataddr((s.smtp_nombre_remitente, s.smtp_remitente or s.smtp_usuario))
    msg["To"] = destinatario
    msg["Subject"] = asunto
    msg["Message-ID"] = make_msgid(domain=(s.smtp_remitente or s.smtp_usuario or "pos.local").split("@")[-1])
    msg.set_content(texto)
    msg.add_attachment(adjunto, maintype="application", subtype="pdf", filename=nombre_adjunto)
    try:
        with conectar() as cli:
            if s.smtp_usuario:
                cli.login(s.smtp_usuario, s.smtp_password)
            rechazados = cli.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise ErrorIntegracion(f"No se pudo enviar el email: {exc.__class__.__name__}: {str(exc)[:200]}") from exc
    if rechazados:
        raise ErrorIntegracion(f"El servidor rechazó el destinatario: {rechazados}")
    return msg["Message-ID"]
