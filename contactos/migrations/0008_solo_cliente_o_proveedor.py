from django.db import migrations, models


def comprobar_que_nadie_es_de_los_dos_tipos(apps, schema_editor):
    """Solo una persona puede decidir si cada uno queda como cliente o como proveedor."""
    # En una migración, `objects` incluye también los eliminados.
    ambos = apps.get_model("contactos", "Contacto").objects.filter(tipo="ambos").count()
    if ambos:
        raise RuntimeError(
            f'Contactos de tipo "Cliente y proveedor", incluidos los eliminados: {ambos}. '
            "Elige uno de los dos tipos con la versión anterior del sistema y vuelve a migrar."
        )


class Migration(migrations.Migration):
    dependencies = [("contactos", "0007_solo_dni")]

    operations = [
        migrations.RunPython(
            comprobar_que_nadie_es_de_los_dos_tipos, migrations.RunPython.noop
        ),
        migrations.RemoveConstraint("contacto", "contacto_tipo_valido"),
        migrations.RemoveConstraint("contacto", "contacto_dni_unico_cliente"),
        migrations.RemoveConstraint("contacto", "contacto_dni_unico_proveedor"),
        migrations.AlterField(
            "contacto",
            "tipo",
            models.CharField(
                choices=[("cliente", "Cliente"), ("proveedor", "Proveedor")], max_length=10
            ),
        ),
        migrations.AddConstraint(
            "contacto",
            models.CheckConstraint(
                name="contacto_tipo_valido",
                condition=models.Q(tipo__in=["cliente", "proveedor"]),
            ),
        ),
        migrations.AddConstraint(
            "contacto",
            models.UniqueConstraint(
                name="contacto_dni_unico_por_tipo",
                fields=["tipo", "dni"],
                condition=models.Q(deleted_at__isnull=True),
            ),
        ),
    ]
