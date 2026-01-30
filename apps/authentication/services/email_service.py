"""
Servicio de envío de emails usando Mailgun API.
"""

import logging
import requests
from typing import Optional, Dict, List, Union
from django.conf import settings
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


class EmailServiceError(Exception):
    """Error en el servicio de email."""
    pass


class EmailService:
    """
    Servicio para envío de emails usando Mailgun API.

    Configuración requerida en settings:
        - MAILGUN_API_KEY: API key de Mailgun
        - MAILGUN_DOMAIN: Dominio configurado en Mailgun
        - MAILGUN_API_URL: URL base de la API (default: https://api.mailgun.net/v3)
        - DEFAULT_FROM_EMAIL: Email remitente por defecto
    """

    def __init__(self):
        self.api_key = settings.MAILGUN_API_KEY
        self.domain = settings.MAILGUN_DOMAIN
        self.api_url = getattr(settings, 'MAILGUN_API_URL', 'https://api.mailgun.net/v3')
        self.from_email = settings.DEFAULT_FROM_EMAIL

        if not self.api_key or not self.domain:
            logger.warning(
                "Mailgun no configurado. Emails se mostrarán en consola. "
                "Configura MAILGUN_API_KEY y MAILGUN_DOMAIN en .env"
            )

    def _is_configured(self) -> bool:
        """Verifica si Mailgun está configurado."""
        return bool(self.api_key and self.domain)

    def send_email(
        self,
        to: Union[str, List[str]],
        subject: str,
        text: str,
        html: Optional[str] = None,
        from_email: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Dict:
        """
        Envía un email usando la API de Mailgun.

        Args:
            to: Email(s) destinatario(s)
            subject: Asunto del email
            text: Contenido en texto plano
            html: Contenido HTML (opcional)
            from_email: Remitente (usa default si no se especifica)
            tags: Tags para tracking en Mailgun

        Returns:
            Dict con respuesta de Mailgun

        Raises:
            EmailServiceError: Si falla el envío
        """
        if not self._is_configured():
            # Fallback a consola en desarrollo
            logger.info(f"""
============ EMAIL (Console Fallback) ============
To: {to}
From: {from_email or self.from_email}
Subject: {subject}
--------------------------------------------------
{text}
==================================================
            """)
            return {'id': 'console-fallback', 'message': 'Email logged to console'}

        # Preparar destinatarios
        if isinstance(to, str):
            to = [to]

        # Construir payload
        data = {
            'from': from_email or self.from_email,
            'to': to,
            'subject': subject,
            'text': text,
        }

        if html:
            data['html'] = html

        if tags:
            data['o:tag'] = tags

        # Enviar request a Mailgun
        try:
            response = requests.post(
                f"{self.api_url}/{self.domain}/messages",
                auth=('api', self.api_key),
                data=data,
                timeout=10
            )

            if response.status_code == 200:
                result = response.json()
                logger.info(f"Email enviado exitosamente a {to}: {result.get('id')}")
                return result
            else:
                error_msg = f"Error de Mailgun: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise EmailServiceError(error_msg)

        except requests.RequestException as e:
            error_msg = f"Error de conexión con Mailgun: {str(e)}"
            logger.error(error_msg)
            raise EmailServiceError(error_msg) from e

    def send_magic_link(
        self,
        email: str,
        token: str,
        frontend_url: Optional[str] = None
    ) -> Dict:
        """
        Envía email con magic link para autenticación.

        Args:
            email: Email del usuario
            token: Token del magic link
            frontend_url: URL del frontend (usa settings si no se especifica)

        Returns:
            Dict con respuesta de Mailgun
        """
        frontend_url = frontend_url or getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
        magic_link_url = f"{frontend_url}/auth/verify?token={token}"

        subject = "Tu enlace de acceso a Giras"

        # Texto plano
        text = f"""
Hola,

Has solicitado acceder a Giras. Haz clic en el siguiente enlace para iniciar sesión:

{magic_link_url}

Este enlace expirará en 15 minutos y solo puede usarse una vez.

Si no solicitaste este enlace, puedes ignorar este email.

--
El equipo de Giras
        """.strip()

        # HTML
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Accede a Giras</title>
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f5f5;">
    <table role="presentation" style="width: 100%; border-collapse: collapse;">
        <tr>
            <td align="center" style="padding: 40px 0;">
                <table role="presentation" style="width: 100%; max-width: 600px; border-collapse: collapse; background-color: #ffffff; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="padding: 40px 40px 20px; text-align: center;">
                            <h1 style="margin: 0; font-size: 28px; font-weight: 700; color: #1a1a1a;">
                                Giras
                            </h1>
                        </td>
                    </tr>

                    <!-- Content -->
                    <tr>
                        <td style="padding: 20px 40px;">
                            <p style="margin: 0 0 20px; font-size: 16px; line-height: 1.5; color: #333333;">
                                Hola,
                            </p>
                            <p style="margin: 0 0 30px; font-size: 16px; line-height: 1.5; color: #333333;">
                                Has solicitado acceder a Giras. Haz clic en el botón de abajo para iniciar sesión:
                            </p>

                            <!-- Button -->
                            <table role="presentation" style="width: 100%; border-collapse: collapse;">
                                <tr>
                                    <td align="center" style="padding: 20px 0;">
                                        <a href="{magic_link_url}"
                                           style="display: inline-block; padding: 16px 32px; font-size: 16px; font-weight: 600; color: #ffffff; background-color: #2563eb; text-decoration: none; border-radius: 8px;">
                                            Iniciar Sesión
                                        </a>
                                    </td>
                                </tr>
                            </table>

                            <p style="margin: 30px 0 0; font-size: 14px; line-height: 1.5; color: #666666;">
                                Este enlace expirará en <strong>15 minutos</strong> y solo puede usarse una vez.
                            </p>

                            <p style="margin: 20px 0 0; font-size: 14px; line-height: 1.5; color: #666666;">
                                Si no puedes hacer clic en el botón, copia y pega este enlace en tu navegador:
                            </p>
                            <p style="margin: 10px 0 0; font-size: 12px; line-height: 1.5; color: #999999; word-break: break-all;">
                                {magic_link_url}
                            </p>
                        </td>
                    </tr>

                    <!-- Footer -->
                    <tr>
                        <td style="padding: 30px 40px; border-top: 1px solid #eeeeee;">
                            <p style="margin: 0; font-size: 12px; line-height: 1.5; color: #999999; text-align: center;">
                                Si no solicitaste este enlace, puedes ignorar este email.
                            </p>
                            <p style="margin: 10px 0 0; font-size: 12px; line-height: 1.5; color: #999999; text-align: center;">
                                &copy; {__import__('datetime').datetime.now().year} Giras. Todos los derechos reservados.
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
        """.strip()

        return self.send_email(
            to=email,
            subject=subject,
            text=text,
            html=html,
            tags=['magic-link', 'auth']
        )

    def send_welcome_email(self, email: str, name: Optional[str] = None) -> Dict:
        """
        Envía email de bienvenida a nuevo usuario.

        Args:
            email: Email del usuario
            name: Nombre del usuario (opcional)

        Returns:
            Dict con respuesta de Mailgun
        """
        greeting = f"Hola {name}" if name else "Hola"

        subject = "Bienvenido a Giras"

        text = f"""
{greeting},

¡Bienvenido a Giras! Tu cuenta ha sido creada exitosamente.

Giras te ayuda a gestionar tus tours y giras de manera eficiente:
- Organiza eventos y actividades
- Gestiona contactos y equipo
- Sincroniza con Google Calendar
- Y mucho más...

Si tienes alguna pregunta, no dudes en contactarnos.

--
El equipo de Giras
        """.strip()

        return self.send_email(
            to=email,
            subject=subject,
            text=text,
            tags=['welcome', 'onboarding']
        )


# Instancia singleton para uso global
email_service = EmailService()
