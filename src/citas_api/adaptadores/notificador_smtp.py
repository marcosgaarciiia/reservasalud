"""Adaptador de notificaciones: la pasarela de ReservaSalud convierte cada correo en un SMS."""

import smtplib
from email.message import EmailMessage

REMITENTE = "avisos@reservasalud.test"
DOMINIO_SMS = "sms.reservasalud.test"


class NotificadorSMTP:
    def __init__(self, host: str, puerto: int, timeout: float = 10):
        self._host = host
        self._puerto = puerto
        self._timeout = timeout

    def enviar(self, telefono: str, asunto: str, texto: str) -> None:
        msg = EmailMessage()
        msg["From"] = REMITENTE
        msg["To"] = f"{telefono.lstrip('+')}@{DOMINIO_SMS}"
        msg["Subject"] = asunto
        msg.set_content(texto)
        # «with» cierra la conexión aunque el envío falle (el heredado no lo hacía).
        with smtplib.SMTP(self._host, self._puerto, timeout=self._timeout) as smtp:
            smtp.send_message(msg)
