from django import forms
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.template.loader import render_to_string

from .email_utils import enviar_correo_html
from .models import Consultas, PaginaContenido, UsuariosPermitidos


class ConsultaForm(forms.ModelForm):
    class Meta:
        model = Consultas
        fields = ['nombre', 'email', 'categoria', 'mensaje']
        labels = {
            'nombre': 'Nombre',
            'email': 'Correo electronico',
            'categoria': 'Categoria',
            'mensaje': 'Mensaje',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tu nombre',
                'autocomplete': 'name',
                'maxlength': '255',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'tu@correo.com',
                'autocomplete': 'email',
            }),
            'categoria': forms.Select(attrs={'class': 'form-control'}),
            'mensaje': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Contanos sobre tu proyecto',
                'rows': 6,
                'maxlength': '2000',
            }),
        }
        error_messages = {
            'nombre': {
                'required': 'Ingresa tu nombre.',
                'max_length': 'El nombre es demasiado largo.',
            },
            'email': {
                'required': 'Ingresa tu correo electronico.',
                'invalid': 'Ingresa un correo electronico valido.',
            },
            'categoria': {
                'required': 'Selecciona una categoria.',
                'invalid_choice': 'Selecciona una categoria valida.',
            },
            'mensaje': {
                'required': 'Escribe tu mensaje.',
            },
        }

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        if len(nombre) < 2:
            raise forms.ValidationError('El nombre debe tener al menos 2 caracteres.')
        return nombre

    def clean_mensaje(self):
        mensaje = self.cleaned_data['mensaje'].strip()
        if len(mensaje) < 10:
            raise forms.ValidationError('El mensaje debe tener al menos 10 caracteres.')
        if len(mensaje) > 2000:
            raise forms.ValidationError('El mensaje no puede superar los 2000 caracteres.')
        return mensaje


class RegistroForm(forms.Form):
    nombre = forms.CharField(
        max_length=150,
        label='Nombre',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Tu nombre',
            'autocomplete': 'given-name',
        }),
    )
    apellido = forms.CharField(
        max_length=150,
        label='Apellido',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Tu apellido',
            'autocomplete': 'family-name',
        }),
    )
    email = forms.EmailField(
        max_length=254,
        label='Correo electronico',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tu@correo.com',
            'autocomplete': 'email',
        }),
    )
    password1 = forms.CharField(
        label='Contrasena',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Crea una contrasena',
            'autocomplete': 'new-password',
        }),
    )
    password2 = forms.CharField(
        label='Repetir contrasena',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repeti la contrasena',
            'autocomplete': 'new-password',
        }),
    )

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        if len(nombre) < 2:
            raise forms.ValidationError('El nombre debe tener al menos 2 caracteres.')
        return nombre

    def clean_apellido(self):
        apellido = self.cleaned_data['apellido'].strip()
        if len(apellido) < 2:
            raise forms.ValidationError('El apellido debe tener al menos 2 caracteres.')
        return apellido

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta con este correo electronico.')
        permitido = UsuariosPermitidos.objects.filter(email__iexact=email).first()
        if permitido is None:
            raise forms.ValidationError('Tu correo no esta habilitado para registrarte.')
        if permitido.usado:
            raise forms.ValidationError('Este correo ya fue utilizado para validar una cuenta.')
        self.permitido = permitido
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('Las contrasenas no coinciden.')
        return password2

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        email = cleaned_data.get('email')
        if password1 and email:
            usuario = User(
                username=email,
                email=email,
                first_name=cleaned_data.get('nombre', ''),
                last_name=cleaned_data.get('apellido', ''),
            )
            try:
                validate_password(password1, usuario)
            except forms.ValidationError as error:
                self.add_error('password1', error)
        return cleaned_data

    def save(self):
        email = self.cleaned_data['email']
        return User.objects.create_user(
            username=email,
            email=email,
            first_name=self.cleaned_data['nombre'],
            last_name=self.cleaned_data['apellido'],
            password=self.cleaned_data['password1'],
            is_active=False,
        )


class LoginForm(forms.Form):
    email = forms.EmailField(
        label='Correo electronico',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tu@correo.com',
            'autocomplete': 'email',
        }),
    )
    password = forms.CharField(
        label='Contrasena',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Tu contrasena',
            'autocomplete': 'current-password',
        }),
    )

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')
        if email and password:
            usuario = User.objects.filter(email__iexact=email).first()
            if usuario is None:
                usuario = User.objects.filter(username__iexact=email).first()
            if usuario is None:
                raise forms.ValidationError('El correo no esta registrado o no esta autorizado.')
            if not usuario.check_password(password):
                raise forms.ValidationError('La contrasena es incorrecta.')
            if not usuario.is_active:
                raise forms.ValidationError('Tu cuenta todavia no esta validada. Revisa el codigo que enviamos a tu correo.')
            self.usuario = usuario
        return cleaned_data


class CodigoValidacionForm(forms.Form):
    email = forms.EmailField(
        label='Correo electronico',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tu@correo.com',
            'autocomplete': 'email',
        }),
    )
    codigo = forms.CharField(
        max_length=10,
        label='Codigo de validacion',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Codigo recibido por correo',
            'autocomplete': 'one-time-code',
        }),
    )

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_codigo(self):
        return self.cleaned_data['codigo'].strip().upper()

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        codigo = cleaned_data.get('codigo')
        if email and codigo:
            permitido = UsuariosPermitidos.objects.filter(email__iexact=email).first()
            if permitido is None:
                raise forms.ValidationError('No hay una solicitud de registro para este correo.')
            usuario = User.objects.filter(email__iexact=email).first()
            if usuario is None:
                raise forms.ValidationError('No existe una cuenta asociada a este correo.')
            if usuario.is_active:
                raise forms.ValidationError('La cuenta ya esta activa. Podes iniciar sesion.')
            if permitido.usado:
                raise forms.ValidationError('Este codigo ya fue utilizado. Solicita ayuda al administrador.')
            if permitido.codigo_validacion.strip().upper() != codigo:
                raise forms.ValidationError('El codigo de validacion es incorrecto.')
            self.permitido = permitido
            self.usuario = usuario
        return cleaned_data


class ContenidoPaginaForm(forms.ModelForm):
    class Meta:
        model = PaginaContenido
        fields = ['titulo', 'contenido']
        labels = {
            'titulo': 'Titulo de la pagina',
            'contenido': 'Contenido',
        }
        widgets = {
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titulo de la pagina',
                'maxlength': '200',
            }),
            'contenido': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Texto de la pagina',
                'rows': 8,
            }),
        }

    def clean_titulo(self):
        titulo = self.cleaned_data['titulo'].strip()
        if len(titulo) < 3:
            raise forms.ValidationError('El titulo debe tener al menos 3 caracteres.')
        return titulo

    def clean_contenido(self):
        contenido = self.cleaned_data['contenido'].strip()
        if len(contenido) < 20:
            raise forms.ValidationError('El contenido debe tener al menos 20 caracteres.')
        return contenido


class RecuperarContrasenaForm(PasswordResetForm):
    email = forms.EmailField(
        label='Correo electronico',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tu@correo.com',
            'autocomplete': 'email',
        }),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if not User.objects.filter(email__iexact=email, is_active=True).exists():
            self.add_error(None, 'No hay ninguna cuenta registrada con este correo electronico.')
        return email

    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email, html_email_template_name=None):
        asunto = ''.join(render_to_string(subject_template_name, context).splitlines())
        enviar_correo_html(asunto, 'recuperar_contrasena', context, [to_email])
