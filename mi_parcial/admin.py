from django.contrib import admin

from .models import Consultas, UsuariosPermitidos


@admin.register(Consultas)
class ConsultasAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'email', 'categoria', 'creado_en')
    list_filter = ('categoria', 'creado_en')
    search_fields = ('nombre', 'email', 'mensaje')
    readonly_fields = ('creado_en',)
    ordering = ('-creado_en',)


@admin.register(UsuariosPermitidos)
class UsuariosPermitidosAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'email', 'codigo_validacion', 'usado', 'creado_en')
    list_filter = ('usado', 'creado_en')
    search_fields = ('nombre', 'email')
    readonly_fields = ('creado_en',)
    ordering = ('-creado_en',)
