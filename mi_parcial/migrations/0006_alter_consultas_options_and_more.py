import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('mi_parcial', '0005_alter_usuariospermitidos_codigo_validacion_and_more'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='consultas',
            options={'ordering': ['-creado_en'], 'verbose_name': 'Consulta', 'verbose_name_plural': 'Consultas'},
        ),
        migrations.AlterModelOptions(
            name='usuariospermitidos',
            options={'ordering': ['-creado_en'], 'verbose_name': 'Usuario permitido', 'verbose_name_plural': 'Usuarios permitidos'},
        ),
        migrations.AddField(
            model_name='consultas',
            name='creado_en',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Fecha de creacion'),
        ),
        migrations.AddField(
            model_name='usuariospermitidos',
            name='creado_en',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Fecha de creacion'),
        ),
        migrations.AddField(
            model_name='usuariospermitidos',
            name='usado',
            field=models.BooleanField(default=False, verbose_name='Usado'),
        ),
        migrations.AlterField(
            model_name='consultas',
            name='categoria',
            field=models.CharField(choices=[('Consulta Comercial', 'Comercial'), ('Consulta Tecnica', 'Tecnica'), ('Consulta de RRHH', 'RRHH'), ('Consulta General', 'General')], default='Consulta General', max_length=50, verbose_name='Categoria'),
        ),
        migrations.AlterField(
            model_name='consultas',
            name='email',
            field=models.EmailField(max_length=255, verbose_name='Correo electronico'),
        ),
        migrations.AlterField(
            model_name='consultas',
            name='mensaje',
            field=models.TextField(verbose_name='Mensaje'),
        ),
        migrations.AlterField(
            model_name='consultas',
            name='nombre',
            field=models.CharField(max_length=255, verbose_name='Nombre'),
        ),
        migrations.AlterField(
            model_name='usuariospermitidos',
            name='codigo_validacion',
            field=models.CharField(blank=True, max_length=10, verbose_name='Codigo de validacion'),
        ),
        migrations.AlterField(
            model_name='usuariospermitidos',
            name='email',
            field=models.EmailField(max_length=254, unique=True, verbose_name='Correo electronico'),
        ),
        migrations.AlterField(
            model_name='usuariospermitidos',
            name='nombre',
            field=models.CharField(max_length=100, verbose_name='Nombre'),
        ),
    ]
