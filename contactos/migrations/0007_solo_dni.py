from django.db import migrations, models


def comprobar_que_todos_usan_dni(apps, schema_editor):
    """Sin el tipo de documento, un pasaporte de 8 dígitos pasaría por DNI: mejor detenerse aquí."""
    # En una migración, `objects` incluye también los eliminados.
    contactos = apps.get_model("contactos", "Contacto").objects
    otros = contactos.exclude(tipo_documento="dni").count()
    if otros:
        raise RuntimeError(
            f"Contactos con un documento que no es DNI, incluidos los eliminados: {otros}. "
            "Corrígelos con la versión anterior del sistema y vuelve a migrar."
        )


class Migration(migrations.Migration):
    dependencies = [("contactos", "0006_documento_unico_por_tipo")]

    operations = [
        # Sin función inversa: el tipo de documento y la razón social no se pueden reconstruir.
        migrations.RunPython(comprobar_que_todos_usan_dni),
        migrations.RemoveConstraint("contacto", "contacto_documento_valido"),
        migrations.RemoveConstraint("contacto", "contacto_ruc_solo_proveedor"),
        migrations.RemoveConstraint("contacto", "contacto_documento_unico_cliente"),
        migrations.RemoveConstraint("contacto", "contacto_documento_unico_proveedor"),
        migrations.RemoveConstraint("contacto", "contacto_razon_social_solo_con_ruc"),
        migrations.RemoveIndex("contacto", "contacto_documento"),
        migrations.RemoveField("contacto", "tipo_documento"),
        migrations.RemoveField("contacto", "razon_social"),
        migrations.RenameField("contacto", "numero_documento", "dni"),
        migrations.AlterField("contacto", "dni", models.CharField("DNI", max_length=8)),
        migrations.AddIndex("contacto", models.Index(fields=["dni"], name="contacto_dni")),
        migrations.AddConstraint(
            "contacto",
            models.CheckConstraint(
                name="contacto_dni_valido", condition=models.Q(dni__regex=r"^[0-9]{8}$")
            ),
        ),
        migrations.AddConstraint(
            "contacto",
            models.UniqueConstraint(
                name="contacto_dni_unico_cliente",
                fields=["dni"],
                condition=models.Q(deleted_at__isnull=True, tipo__in=["cliente", "ambos"]),
            ),
        ),
        migrations.AddConstraint(
            "contacto",
            models.UniqueConstraint(
                name="contacto_dni_unico_proveedor",
                fields=["dni"],
                condition=models.Q(deleted_at__isnull=True, tipo__in=["proveedor", "ambos"]),
            ),
        ),
    ]
