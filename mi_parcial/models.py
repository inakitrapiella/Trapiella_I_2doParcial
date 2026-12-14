import secrets
import string

from django.db import models
from django.utils import timezone


class Categoria(models.TextChoices):
    COMERCIAL = 'Consulta Comercial', 'Comercial'
    TECNICA = 'Consulta Tecnica', 'Tecnica'
    RRHH = 'Consulta de RRHH', 'RRHH'
    GENERAL = 'Consulta General', 'General'


class Consultas(models.Model):
    nombre = models.CharField(max_length=255, verbose_name='Nombre')
    email = models.EmailField(max_length=255, verbose_name='Correo electronico')
    mensaje = models.TextField(verbose_name='Mensaje')
    categoria = models.CharField(
        max_length=50,
        choices=Categoria.choices,
        default=Categoria.GENERAL,
        verbose_name='Categoria',
    )
    creado_en = models.DateTimeField(default=timezone.now, verbose_name='Fecha de creacion')

    class Meta:
        ordering = ['-creado_en']
        verbose_name = 'Consulta'
        verbose_name_plural = 'Consultas'

    def __str__(self):
        return f'{self.nombre} - {self.email}'


class UsuariosPermitidos(models.Model):
    nombre = models.CharField(max_length=100, verbose_name='Nombre')
    email = models.EmailField(unique=True, verbose_name='Correo electronico')
    codigo_validacion = models.CharField(max_length=10, blank=True, verbose_name='Codigo de validacion')
    usado = models.BooleanField(default=False, verbose_name='Usado')
    creado_en = models.DateTimeField(default=timezone.now, verbose_name='Fecha de creacion')

    class Meta:
        ordering = ['-creado_en']
        verbose_name = 'Usuario permitido'
        verbose_name_plural = 'Usuarios permitidos'

    def save(self, *args, **kwargs):
        if not self.codigo_validacion:
            alfabeto = string.ascii_uppercase + string.digits
            self.codigo_validacion = ''.join(secrets.choice(alfabeto) for _ in range(8))
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class PaginaContenido(models.Model):
    titulo = models.CharField(max_length=200, verbose_name='Titulo')
    contenido = models.TextField(verbose_name='Contenido')

    class Meta:
        verbose_name = 'Contenido de pagina'
        verbose_name_plural = 'Contenidos de paginas'

    def __str__(self):
        return self.titulo
