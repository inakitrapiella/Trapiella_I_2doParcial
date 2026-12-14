import html

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.utils.html import strip_tags


def enviar_correo_html(asunto, plantilla, contexto, destinatarios):
    sitio = settings.SITE_URL.rstrip('/')
    datos = {
        'asunto': asunto,
        'site_url': sitio,
        'logo_url': f"{sitio}{static('images/logo.png')}",
    }
    datos.update(contexto)
    cuerpo_html = render_to_string(f'emails/{plantilla}.html', datos)
    cuerpo_texto = html.unescape(strip_tags(cuerpo_html)).strip()
    correo = EmailMultiAlternatives(
        asunto,
        cuerpo_texto,
        settings.DEFAULT_FROM_EMAIL,
        destinatarios,
    )
    correo.attach_alternative(cuerpo_html, 'text/html')
    correo.send(fail_silently=False)
