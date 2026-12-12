from django.db import migrations

# La función se creó en la migración 0003 y la comparten todas las auditorías.
CREAR = """
CREATE TRIGGER auditoriapermisos_solo_insercion
    BEFORE UPDATE OR DELETE ON cuentas_auditoriapermisos
    FOR EACH ROW EXECUTE FUNCTION impedir_cambios_en_auditoria();
"""

DESHACER = "DROP TRIGGER auditoriapermisos_solo_insercion ON cuentas_auditoriapermisos;"


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0005_auditoriapermisos")]

    operations = [migrations.RunSQL(CREAR, DESHACER)]
