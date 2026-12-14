from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .email_utils import enviar_correo_html
from .forms import (
    CodigoValidacionForm,
    ConsultaForm,
    ContenidoPaginaForm,
    LoginForm,
    RecuperarContrasenaForm,
    RegistroForm,
)
from .models import Categoria, Consultas, PaginaContenido
from .serializers import ConsultaSerializer
from .services import clasificar_consulta, enviar_codigo_validacion, obtener_clima_buenos_aires


def staff_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, 'Acceso restringido: esta seccion es solo para administradores.')
            return redirect('index')
        return view_func(request, *args, **kwargs)
    return _wrapped


def pagina_inicio(request):
    return render(request, 'mi_parcial/index.html')


def servicios(request):
    return render(request, 'mi_parcial/servicios.html')


def nosotros(request):
    contenido = PaginaContenido.objects.first()
    return render(request, 'mi_parcial/nosotros.html', {'contenido': contenido})


def contacto(request):
    if request.method == 'POST':
        form = ConsultaForm(request.POST)
        if form.is_valid():
            consulta = form.save(commit=False)
            if consulta.categoria == Categoria.GENERAL.value:
                consulta.categoria = clasificar_consulta(consulta.mensaje)
            consulta.save()
            asunto = 'Nueva consulta desde el sitio web'
            try:
                enviar_correo_html(
                    asunto,
                    'consulta',
                    {'consulta': consulta},
                    [settings.CONTACT_EMAIL],
                )
            except Exception:
                messages.warning(request, 'La consulta se guardo, pero no se pudo enviar la notificacion por correo.')
            messages.success(request, 'Tu consulta fue enviada con exito. Te vamos a responder a la brevedad.')
            return redirect('contacto')
        messages.error(request, 'Revisa los datos del formulario.')
    else:
        form = ConsultaForm()
    return render(request, 'mi_parcial/contacto.html', {'form': form})


def clima(request):
    return render(request, 'mi_parcial/clima.html', {'clima': obtener_clima_buenos_aires()})


def registro(request):
    if request.user.is_authenticated:
        return redirect('dashboard' if request.user.is_staff else 'index')

    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            try:
                enviar_codigo_validacion(form.permitido)
                messages.success(request, 'Cuenta creada. Revisa tu correo para obtener el codigo de validacion.')
            except Exception:
                messages.warning(request, 'La cuenta fue creada, pero no se pudo enviar el correo. Contacta al administrador.')
            request.session['email_validacion'] = usuario.email
            return redirect('validar_codigo')
        messages.error(request, 'No se pudo completar el registro.')
    else:
        form = RegistroForm()

    return render(request, 'mi_parcial/registro.html', {'form': form})


def validar_codigo(request):
    if request.user.is_authenticated:
        return redirect('dashboard' if request.user.is_staff else 'index')

    initial = {'email': request.session.get('email_validacion', '')}

    if request.method == 'POST':
        form = CodigoValidacionForm(request.POST)
        if form.is_valid():
            usuario = form.usuario
            permitido = form.permitido
            usuario.is_active = True
            usuario.save(update_fields=['is_active'])
            permitido.usado = True
            permitido.save(update_fields=['usado'])
            request.session.pop('email_validacion', None)
            login(request, usuario)
            messages.success(request, 'Cuenta validada correctamente. Bienvenido/a.')
            return redirect('dashboard' if usuario.is_staff else 'index')
        messages.error(request, 'No se pudo validar la cuenta.')
    else:
        form = CodigoValidacionForm(initial=initial)

    return render(request, 'mi_parcial/validar_codigo.html', {'form': form})


def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect('dashboard' if request.user.is_staff else 'index')

    next_url = request.POST.get('next') or request.GET.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            login(request, form.usuario)
            messages.success(request, f'Bienvenido/a, {form.usuario.first_name or form.usuario.username}.')
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('dashboard' if form.usuario.is_staff else 'index')
        messages.error(request, 'No se pudo iniciar sesion.')
    else:
        form = LoginForm(initial={'email': request.GET.get('email', '')})

    return render(request, 'mi_parcial/login.html', {'form': form, 'next': next_url})


@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.success(request, 'Sesion cerrada correctamente.')
    return redirect('login')


class RecuperarContrasenaView(PasswordResetView):
    form_class = RecuperarContrasenaForm
    subject_template_name = 'registration/password_reset_subject.txt'
    success_url = reverse_lazy('password_reset_done')


class ConfirmarContrasenaView(PasswordResetConfirmView):
    template_name = 'registration/password_reset_confirm.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(self.request, 'Contrasena modificada correctamente. Inicia sesion con la nueva contrasena.')
        return respuesta


@staff_required
def dashboard(request):
    consultas = Consultas.objects.all()
    ahora = timezone.now()
    conteo = {
        fila['categoria']: fila['total']
        for fila in consultas.values('categoria').annotate(total=Count('id'))
    }
    estadisticas = [
        {'valor': valor, 'etiqueta': etiqueta, 'total': conteo.get(valor, 0)}
        for valor, etiqueta in Categoria.choices
    ]
    contexto = {
        'total_consultas': consultas.count(),
        'estadisticas': estadisticas,
        'ultimas_24h': consultas.filter(creado_en__gte=ahora - timedelta(hours=24)).count(),
        'ultimos_7dias': consultas.filter(creado_en__gte=ahora - timedelta(days=7)).count(),
        'recientes': consultas[:5],
    }
    return render(request, 'mi_parcial/dashboard.html', contexto)


@staff_required
def cms(request):
    contenido = PaginaContenido.objects.first()
    if contenido is None:
        contenido = PaginaContenido.objects.create(titulo='Sobre Nosotros', contenido='')

    if request.method == 'POST':
        form = ContenidoPaginaForm(request.POST, instance=contenido)
        if form.is_valid():
            form.save()
            messages.success(request, 'El contenido de la pagina Nosotros se guardo correctamente.')
            return redirect('cms')
        messages.error(request, 'Revisa los datos del formulario.')
    else:
        form = ContenidoPaginaForm(instance=contenido)

    return render(request, 'mi_parcial/cms.html', {'form': form, 'contenido': contenido})


@staff_required
def listadoconsultas(request):
    consultas = Consultas.objects.all()
    busqueda = request.GET.get('q', '').strip()
    categoria = request.GET.get('categoria', '').strip()

    if busqueda:
        consultas = consultas.filter(
            Q(nombre__icontains=busqueda)
            | Q(email__icontains=busqueda)
            | Q(mensaje__icontains=busqueda)
        )
    if categoria in Categoria.values:
        consultas = consultas.filter(categoria=categoria)

    paginador = Paginator(consultas, 10)
    page_obj = paginador.get_page(request.GET.get('page'))
    contexto = {
        'consultas': page_obj,
        'page_obj': page_obj,
        'busqueda': busqueda,
        'categoria_actual': categoria,
        'categorias': Categoria.choices,
        'total_filtrado': paginador.count,
    }
    return render(request, 'mi_parcial/listadoconsultas.html', contexto)


@staff_required
def modificar_consulta(request, consulta_id):
    consulta = get_object_or_404(Consultas, id=consulta_id)

    if request.method == 'POST':
        form = ConsultaForm(request.POST, instance=consulta)
        if form.is_valid():
            form.save()
            messages.success(request, 'Consulta modificada correctamente.')
            return redirect('listadoconsultas')
        messages.error(request, 'Revisa los datos del formulario.')
    else:
        form = ConsultaForm(instance=consulta)

    return render(request, 'mi_parcial/modificarconsulta.html', {'form': form, 'consulta': consulta})


@staff_required
@require_POST
def eliminar_consulta(request, consulta_id):
    consulta = get_object_or_404(Consultas, id=consulta_id)
    consulta.delete()
    messages.success(request, 'Consulta eliminada correctamente.')
    return redirect('listadoconsultas')


@api_view(['GET'])
@permission_classes([IsAdminUser])
def api_consultas(request):
    consultas = Consultas.objects.all()
    categoria = request.query_params.get('categoria', '').strip()

    if categoria in Categoria.values:
        consultas = consultas.filter(categoria=categoria)

    paginador = Paginator(consultas, 10)
    page_obj = paginador.get_page(request.query_params.get('page', 1))
    serializer = ConsultaSerializer(page_obj, many=True)
    return Response({
        'count': paginador.count,
        'page': page_obj.number,
        'pages': paginador.num_pages,
        'results': serializer.data,
    })
