from django.contrib.auth.views import PasswordResetDoneView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.pagina_inicio, name='index'),
    path('servicios/', views.servicios, name='servicios'),
    path('nosotros/', views.nosotros, name='nosotros'),
    path('contacto/', views.contacto, name='contacto'),
    path('clima/', views.clima, name='clima'),
    path('registro/', views.registro, name='registro'),
    path('validar/', views.validar_codigo, name='validar_codigo'),
    path('login/', views.iniciar_sesion, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('olvide-contrasena/', views.RecuperarContrasenaView.as_view(), name='password_reset'),
    path('olvide-contrasena/enviado/', PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('restablecer/<uidb64>/<token>/', views.ConfirmarContrasenaView.as_view(), name='password_reset_confirm'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('cms/', views.cms, name='cms'),
    path('listadoconsultas/', views.listadoconsultas, name='listadoconsultas'),
    path('modificarconsultas/<int:consulta_id>/', views.modificar_consulta, name='modificar_consulta'),
    path('eliminarconsultas/<int:consulta_id>/', views.eliminar_consulta, name='eliminar_consulta'),
    path('api/consultas/', views.api_consultas, name='api_consultas'),
]
