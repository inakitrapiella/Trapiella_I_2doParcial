import json
import unicodedata
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.core.cache import cache

from .email_utils import enviar_correo_html
from .models import Categoria


CODIGOS_CLIMA = {
    0: 'Cielo despejado',
    1: 'Mayormente despejado',
    2: 'Parcialmente nublado',
    3: 'Nublado',
    45: 'Niebla',
    48: 'Niebla con escarcha',
    51: 'Llovizna ligera',
    53: 'Llovizna moderada',
    55: 'Llovizna intensa',
    56: 'Llovizna helada ligera',
    57: 'Llovizna helada intensa',
    61: 'Lluvia ligera',
    63: 'Lluvia moderada',
    65: 'Lluvia intensa',
    66: 'Lluvia helada ligera',
    67: 'Lluvia helada intensa',
    71: 'Nieve ligera',
    73: 'Nieve moderada',
    75: 'Nieve intensa',
    77: 'Granos de nieve',
    80: 'Chubascos ligeros',
    81: 'Chubascos moderados',
    82: 'Chubascos fuertes',
    85: 'Chubascos de nieve ligeros',
    86: 'Chubascos de nieve fuertes',
    95: 'Tormenta',
    96: 'Tormenta con granizo ligero',
    99: 'Tormenta con granizo fuerte',
}

PALABRAS_CATEGORIA = {
    Categoria.COMERCIAL: [
        'precio', 'costo', 'tarifa', 'compra', 'presupuesto', 'cotizacion',
        'pago', 'plan', 'contratar',
    ],
    Categoria.TECNICA: [
        'soporte', 'error', 'problema', 'ayuda', 'falla', 'bug', 'tecnico',
        'funciona', 'mantenimiento',
    ],
    Categoria.RRHH: [
        'trabajo', 'cv', 'empleo', 'linkedin', 'curriculum', 'busqueda laboral',
        'postulacion', 'practica',
    ],
}


def normalizar_texto(texto):
    sin_acentos = unicodedata.normalize('NFKD', texto or '').encode('ascii', 'ignore').decode('ascii')
    return sin_acentos.lower().strip()


def clasificar_consulta(mensaje):
    texto = normalizar_texto(mensaje)
    for categoria, palabras in PALABRAS_CATEGORIA.items():
        if any(palabra in texto for palabra in palabras):
            return categoria.value
    return Categoria.GENERAL.value


def descripcion_clima(codigo):
    if codigo is None:
        return 'Condicion desconocida'
    return CODIGOS_CLIMA.get(int(codigo), 'Condicion desconocida')


def enviar_codigo_validacion(permitido):
    asunto = 'Valida tu cuenta - WhiteSpace Studio'
    enviar_correo_html(
        asunto,
        'codigo_validacion',
        {'permitido': permitido},
        [permitido.email],
    )


def obtener_clima_buenos_aires():
    datos = cache.get('clima_buenos_aires')
    if datos is not None:
        return datos

    parametros = {
        'latitude': -34.6037,
        'longitude': -58.3816,
        'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m',
        'daily': 'weather_code,temperature_2m_max,temperature_2m_min',
        'timezone': 'America/Argentina/Buenos_Aires',
        'forecast_days': 5,
    }
    url = f'http://api.open-meteo.com/v1/forecast?{urlencode(parametros)}'
    solicitud = Request(url, headers={'User-Agent': 'WhiteSpaceStudio/1.0'})

    try:
        with urlopen(solicitud, timeout=8) as respuesta:
            payload = json.loads(respuesta.read().decode('utf-8'))
    except Exception:
        return {
            'error': 'No se pudo obtener el clima de Buenos Aires en este momento. Intenta nuevamente mas tarde.'
        }

    actual = payload.get('current', {})
    diario = payload.get('daily', {})
    fechas = diario.get('time', [])
    codigos = diario.get('weather_code', [])
    maximas = diario.get('temperature_2m_max', [])
    minimas = diario.get('temperature_2m_min', [])

    actualizado = actual.get('time') or ''
    if actualizado:
        try:
            actualizado = datetime.strptime(actualizado, '%Y-%m-%dT%H:%M').strftime('%d/%m/%Y %H:%M')
        except ValueError:
            pass

    pronostico = []
    for indice, fecha in enumerate(fechas):
        fecha_corta = fecha
        try:
            fecha_corta = datetime.strptime(fecha, '%Y-%m-%d').strftime('%d/%m')
        except ValueError:
            pass
        pronostico.append({
            'fecha': fecha,
            'fecha_corta': fecha_corta,
            'descripcion': descripcion_clima(codigos[indice] if indice < len(codigos) else None),
            'maxima': maximas[indice] if indice < len(maximas) else None,
            'minima': minimas[indice] if indice < len(minimas) else None,
        })

    datos = {
        'ciudad': 'Buenos Aires, Argentina',
        'actual': {
            'temperatura': actual.get('temperature_2m'),
            'sensacion': actual.get('apparent_temperature'),
            'humedad': actual.get('relative_humidity_2m'),
            'viento': actual.get('wind_speed_10m'),
            'precipitacion': actual.get('precipitation'),
            'descripcion': descripcion_clima(actual.get('weather_code')),
            'actualizado': actualizado,
        },
        'pronostico': pronostico,
    }
    cache.set('clima_buenos_aires', datos, 600)
    return datos
