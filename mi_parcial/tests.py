import io
import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Categoria, Consultas, UsuariosPermitidos
from .services import clasificar_consulta, obtener_clima_buenos_aires


class ClasificacionTests(TestCase):
    def test_clasifica_consulta_comercial(self):
        self.assertEqual(
            clasificar_consulta('Quiero saber el precio de un proyecto'),
            Categoria.COMERCIAL.value,
        )

    def test_clasifica_consulta_tecnica(self):
        self.assertEqual(
            clasificar_consulta('Tengo un error en el sitio'),
            Categoria.TECNICA.value,
        )

    def test_clasifica_consulta_rrhh(self):
        self.assertEqual(
            clasificar_consulta('Quiero enviar mi CV para trabajar con ustedes'),
            Categoria.RRHH.value,
        )

    def test_clasifica_consulta_general(self):
        self.assertEqual(
            clasificar_consulta('Queria hacerles una consulta'),
            Categoria.GENERAL.value,
        )


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    CONTACT_EMAIL='destino@test.com',
)
class ContactoTests(TestCase):
    def test_formulario_valido_guarda_consulta_y_envia_correo(self):
        respuesta = self.client.post(reverse('contacto'), {
            'nombre': 'Ana Perez',
            'email': 'ana@test.com',
            'categoria': Categoria.GENERAL.value,
            'mensaje': 'Necesito saber el precio de un proyecto de branding.',
        })

        self.assertRedirects(respuesta, reverse('contacto'))
        self.assertEqual(Consultas.objects.count(), 1)
        consulta = Consultas.objects.first()
        self.assertEqual(consulta.categoria, Categoria.COMERCIAL.value)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['destino@test.com'])

    def test_formulario_invalido_no_guarda_consulta(self):
        respuesta = self.client.post(reverse('contacto'), {
            'nombre': 'A',
            'email': 'no-es-email',
            'categoria': '',
            'mensaje': 'corto',
        })

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Consultas.objects.count(), 0)
        self.assertContains(respuesta, 'Ingresa un correo electronico valido.')


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class RegistroTests(TestCase):
    def setUp(self):
        self.permitido = UsuariosPermitidos.objects.create(
            nombre='Ana Perez',
            email='ana@test.com',
        )

    def test_registro_permitido_crea_usuario_inactivo_y_envia_codigo(self):
        respuesta = self.client.post(reverse('registro'), {
            'nombre': 'Ana',
            'apellido': 'Perez',
            'email': 'ana@test.com',
            'password1': 'ClaveSegura123',
            'password2': 'ClaveSegura123',
        })

        self.assertRedirects(respuesta, reverse('validar_codigo'))
        usuario = User.objects.get(email='ana@test.com')
        self.assertFalse(usuario.is_active)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.permitido.codigo_validacion, mail.outbox[0].body)

    def test_registro_no_permitido_es_rechazado(self):
        respuesta = self.client.post(reverse('registro'), {
            'nombre': 'Otra',
            'apellido': 'Persona',
            'email': 'otra@test.com',
            'password1': 'ClaveSegura123',
            'password2': 'ClaveSegura123',
        })

        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(User.objects.filter(email='otra@test.com').exists())
        self.assertEqual(len(mail.outbox), 0)
        self.assertContains(respuesta, 'no esta habilitado')

    def test_registro_con_correo_ya_usado_es_rechazado(self):
        self.permitido.usado = True
        self.permitido.save()

        respuesta = self.client.post(reverse('registro'), {
            'nombre': 'Ana',
            'apellido': 'Perez',
            'email': 'ana@test.com',
            'password1': 'ClaveSegura123',
            'password2': 'ClaveSegura123',
        })

        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(User.objects.filter(email='ana@test.com').exists())

    def test_validar_codigo_activa_cuenta(self):
        usuario = User.objects.create_user(
            username='ana@test.com',
            email='ana@test.com',
            password='ClaveSegura123',
            is_active=False,
        )

        respuesta = self.client.post(reverse('validar_codigo'), {
            'email': 'ana@test.com',
            'codigo': self.permitido.codigo_validacion,
        })

        usuario.refresh_from_db()
        self.permitido.refresh_from_db()
        self.assertRedirects(respuesta, reverse('index'))
        self.assertTrue(usuario.is_active)
        self.assertTrue(self.permitido.usado)
        self.assertEqual(int(self.client.session['_auth_user_id']), usuario.id)

    def test_codigo_incorrecto_no_activa_cuenta(self):
        usuario = User.objects.create_user(
            username='ana@test.com',
            email='ana@test.com',
            password='ClaveSegura123',
            is_active=False,
        )

        respuesta = self.client.post(reverse('validar_codigo'), {
            'email': 'ana@test.com',
            'codigo': 'INCORRECTO',
        })

        usuario.refresh_from_db()
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(usuario.is_active)
        self.assertContains(respuesta, 'incorrecto')


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='usuario@test.com',
            email='usuario@test.com',
            password='ClaveSegura123',
            first_name='Usuario',
        )

    def test_login_por_email(self):
        respuesta = self.client.post(reverse('login'), {
            'email': 'usuario@test.com',
            'password': 'ClaveSegura123',
        })

        self.assertRedirects(respuesta, reverse('index'))
        self.assertEqual(int(self.client.session['_auth_user_id']), self.usuario.id)

    def test_login_con_password_incorrecta(self):
        respuesta = self.client.post(reverse('login'), {
            'email': 'usuario@test.com',
            'password': 'Incorrecta123',
        })

        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertContains(respuesta, 'contrasena es incorrecta')

    def test_login_con_cuenta_inactiva(self):
        self.usuario.is_active = False
        self.usuario.save()

        respuesta = self.client.post(reverse('login'), {
            'email': 'usuario@test.com',
            'password': 'ClaveSegura123',
        })

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'no esta validada')

    def test_logout_por_post(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(reverse('logout'))
        self.assertRedirects(respuesta, reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_por_get_no_esta_permitido(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse('logout'))
        self.assertEqual(respuesta.status_code, 405)


class PanelTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username='admin@test.com',
            email='admin@test.com',
            password='ClaveSegura123',
            is_staff=True,
        )
        self.normal = User.objects.create_user(
            username='normal@test.com',
            email='normal@test.com',
            password='ClaveSegura123',
        )
        self.comercial = Consultas.objects.create(
            nombre='Ana',
            email='ana@test.com',
            mensaje='Necesito precios',
            categoria=Categoria.COMERCIAL.value,
        )
        self.tecnica = Consultas.objects.create(
            nombre='Luis',
            email='luis@test.com',
            mensaje='Tengo un error',
            categoria=Categoria.TECNICA.value,
        )

    def test_dashboard_anonimo_redirige_al_login(self):
        respuesta = self.client.get(reverse('dashboard'))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse('login'), respuesta.url)

    def test_dashboard_usuario_normal_es_restringido(self):
        self.client.force_login(self.normal)
        respuesta = self.client.get(reverse('dashboard'))
        self.assertRedirects(respuesta, reverse('index'))

    def test_dashboard_staff_muestra_estadisticas(self):
        self.client.force_login(self.staff)
        respuesta = self.client.get(reverse('dashboard'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['total_consultas'], 2)
        self.assertEqual(respuesta.context['ultimas_24h'], 2)
        self.assertEqual(len(respuesta.context['estadisticas']), 4)

    def test_listado_staff_muestra_consultas(self):
        self.client.force_login(self.staff)
        respuesta = self.client.get(reverse('listadoconsultas'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Ana')
        self.assertContains(respuesta, 'Luis')

    def test_listado_filtra_por_categoria(self):
        self.client.force_login(self.staff)
        respuesta = self.client.get(reverse('listadoconsultas'), {
            'categoria': Categoria.COMERCIAL.value,
        })
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Ana')
        self.assertNotContains(respuesta, 'Luis')

    def test_modificar_consulta(self):
        self.client.force_login(self.staff)
        respuesta = self.client.post(reverse('modificar_consulta', args=[self.comercial.id]), {
            'nombre': 'Ana Actualizada',
            'email': 'ana@test.com',
            'categoria': Categoria.RRHH.value,
            'mensaje': 'Ahora busco trabajo',
        })

        self.assertRedirects(respuesta, reverse('listadoconsultas'))
        self.comercial.refresh_from_db()
        self.assertEqual(self.comercial.nombre, 'Ana Actualizada')
        self.assertEqual(self.comercial.categoria, Categoria.RRHH.value)

    def test_eliminar_consulta_por_post(self):
        self.client.force_login(self.staff)
        respuesta = self.client.post(reverse('eliminar_consulta', args=[self.comercial.id]))
        self.assertRedirects(respuesta, reverse('listadoconsultas'))
        self.assertFalse(Consultas.objects.filter(id=self.comercial.id).exists())

    def test_eliminar_consulta_por_get_no_esta_permitido(self):
        self.client.force_login(self.staff)
        respuesta = self.client.get(reverse('eliminar_consulta', args=[self.comercial.id]))
        self.assertEqual(respuesta.status_code, 405)
        self.assertTrue(Consultas.objects.filter(id=self.comercial.id).exists())


class ApiTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username='admin@test.com',
            email='admin@test.com',
            password='ClaveSegura123',
            is_staff=True,
        )
        for indice in range(12):
            Consultas.objects.create(
                nombre=f'Persona {indice}',
                email=f'persona{indice}@test.com',
                mensaje='Consulta de prueba',
                categoria=Categoria.GENERAL.value,
            )

    def test_api_requiere_autenticacion(self):
        respuesta = self.client.get(reverse('api_consultas'))
        self.assertIn(respuesta.status_code, (401, 403))

    def test_api_devuelve_paginacion_para_staff(self):
        self.client.force_login(self.staff)
        respuesta = self.client.get(reverse('api_consultas'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['count'], 12)
        self.assertEqual(len(respuesta.json()['results']), 10)


class ClimaTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_obtener_clima_ok(self):
        payload = {
            'current': {
                'time': '2026-11-03T10:00',
                'temperature_2m': 24.5,
                'relative_humidity_2m': 60,
                'apparent_temperature': 25.1,
                'precipitation': 0,
                'weather_code': 1,
                'wind_speed_10m': 12.3,
            },
            'daily': {
                'time': ['2026-11-03', '2026-11-04'],
                'weather_code': [1, 3],
                'temperature_2m_max': [26, 24],
                'temperature_2m_min': [17, 16],
            },
        }
        respuesta_falsa = io.BytesIO(json.dumps(payload).encode('utf-8'))

        with patch('mi_parcial.services.urlopen', return_value=respuesta_falsa):
            datos = obtener_clima_buenos_aires()

        self.assertEqual(datos['ciudad'], 'Buenos Aires, Argentina')
        self.assertEqual(datos['actual']['temperatura'], 24.5)
        self.assertEqual(len(datos['pronostico']), 2)
        self.assertEqual(datos['pronostico'][0]['fecha_corta'], '03/11')

    def test_obtener_clima_con_error(self):
        cache.clear()
        with patch('mi_parcial.services.urlopen', side_effect=Exception('sin red')):
            datos = obtener_clima_buenos_aires()

        self.assertIn('error', datos)

    def test_vista_clima(self):
        datos = {
            'ciudad': 'Buenos Aires, Argentina',
            'actual': {
                'temperatura': 24,
                'sensacion': 25,
                'humedad': 60,
                'viento': 10,
                'precipitacion': 0,
                'descripcion': 'Cielo despejado',
                'actualizado': '03/11/2026 10:00',
            },
            'pronostico': [],
        }
        with patch('mi_parcial.views.obtener_clima_buenos_aires', return_value=datos):
            respuesta = self.client.get(reverse('clima'))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Buenos Aires')
        self.assertContains(respuesta, '24')


class PaginasTests(TestCase):
    def test_paginas_publicas(self):
        for nombre in ('index', 'servicios', 'nosotros', 'contacto', 'registro', 'login', 'validar_codigo'):
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, 200, nombre)
