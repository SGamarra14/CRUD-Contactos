from django.db import migrations

# La función se comparte con la auditoría de contactos. El código de error "restrict_violation"
# hace que Django lo reciba como IntegrityError, igual que cualquier otra restricción.
CREAR = """
CREATE FUNCTION impedir_cambios_en_auditoria() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'La auditoría no se puede modificar ni borrar'
        USING ERRCODE = 'restrict_violation';
END;
$$;

CREATE TRIGGER auditoriacuenta_solo_insercion
    BEFORE UPDATE OR DELETE ON cuentas_auditoriacuenta
    FOR EACH ROW EXECUTE FUNCTION impedir_cambios_en_auditoria();
"""

DESHACER = """
DROP TRIGGER auditoriacuenta_solo_insercion ON cuentas_auditoriacuenta;
DROP FUNCTION impedir_cambios_en_auditoria();
"""


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0002_auditoriacuenta")]

    operations = [migrations.RunSQL(CREAR, DESHACER)]
