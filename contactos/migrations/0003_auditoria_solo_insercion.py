from django.db import migrations

CREAR = """
CREATE TRIGGER auditoriacontacto_solo_insercion
    BEFORE UPDATE OR DELETE ON contactos_auditoriacontacto
    FOR EACH ROW EXECUTE FUNCTION impedir_cambios_en_auditoria();
"""

DESHACER = "DROP TRIGGER auditoriacontacto_solo_insercion ON contactos_auditoriacontacto;"


class Migration(migrations.Migration):
    dependencies = [
        ("contactos", "0002_auditoriacontacto"),
        # Aquí se crea la función impedir_cambios_en_auditoria().
        ("cuentas", "0003_auditoria_solo_insercion"),
    ]

    operations = [migrations.RunSQL(CREAR, DESHACER)]
