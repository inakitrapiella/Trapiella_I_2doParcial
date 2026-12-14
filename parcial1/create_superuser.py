import os

import django
from django.db.utils import OperationalError

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'parcial1.settings')
django.setup()

from django.contrib.auth import get_user_model


try:
    User = get_user_model()
    usuario = os.environ.get('SUPERUSER_USERNAME', 'postgres')
    correo = os.environ.get('SUPERUSER_EMAIL', 'admin@mail.com')
    password = os.environ.get('SUPERUSER_PASSWORD')

    if not password:
        print('Configura SUPERUSER_PASSWORD para crear el superusuario.')
    elif not User.objects.filter(username=usuario).exists():
        User.objects.create_superuser(
            username=usuario,
            email=correo,
            password=password,
        )
        print("Superusuario creado")
    else:
        print("El superusuario ya existe")

except OperationalError:
    print("La base de datos aun no esta lista. Intenta de nuevo tras migraciones.")
