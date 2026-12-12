from django.db import migrations

# Un CHECK no sirve: no conoce el valor anterior. El código de error "restrict_violation" hace que
# Django lo reciba como IntegrityError, igual que cualquier otra restricción.
CREAR = """
CREATE FUNCTION impedir_cambio_de_tipo() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'El tipo de un contacto no se puede cambiar (contacto_tipo_fijo)'
        USING ERRCODE = 'restrict_violation';
END;
$$;

CREATE TRIGGER contacto_tipo_fijo
    BEFORE UPDATE ON contactos_contacto
    FOR EACH ROW WHEN (OLD.tipo IS DISTINCT FROM NEW.tipo)
    EXECUTE FUNCTION impedir_cambio_de_tipo();
"""

DESHACER = """
DROP TRIGGER contacto_tipo_fijo ON contactos_contacto;
DROP FUNCTION impedir_cambio_de_tipo();
"""


class Migration(migrations.Migration):
    dependencies = [("contactos", "0009_permisos_por_tipo")]

    operations = [migrations.RunSQL(CREAR, DESHACER)]
