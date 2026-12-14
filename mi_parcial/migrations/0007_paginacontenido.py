from django.db import migrations, models


def crear_contenido_inicial(apps, schema_editor):
    PaginaContenido = apps.get_model('mi_parcial', 'PaginaContenido')
    PaginaContenido.objects.get_or_create(
        pk=1,
        defaults={
            'titulo': 'Sobre Nosotros',
            'contenido': (
                'En WhiteSpace Studio nos dedicamos a crear experiencias visuales unicas que '
                'potencian la identidad de las marcas. Nuestro equipo esta conformado por '
                'disenadores apasionados por el detalle, la innovacion y la funcionalidad. '
                'Combinamos diseno estrategico y creatividad para lograr resultados '
                'impactantes en branding y UX/UI.'
            ),
        },
    )


def eliminar_contenido_inicial(apps, schema_editor):
    PaginaContenido = apps.get_model('mi_parcial', 'PaginaContenido')
    PaginaContenido.objects.filter(pk=1).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('mi_parcial', '0006_alter_consultas_options_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='PaginaContenido',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo', models.CharField(max_length=200, verbose_name='Titulo')),
                ('contenido', models.TextField(verbose_name='Contenido')),
            ],
            options={
                'verbose_name': 'Contenido de pagina',
                'verbose_name_plural': 'Contenidos de paginas',
            },
        ),
        migrations.RunPython(crear_contenido_inicial, eliminar_contenido_inicial),
    ]
