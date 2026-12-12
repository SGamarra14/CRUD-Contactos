"""Reglas de negocio de los contactos. Ninguna función conoce la petición web ni las plantillas."""
import re
import unicodedata
from contextlib import contextmanager, nullcontext, suppress

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.db import connection, transaction
from django.db.models import CharField, Exists, OuterRef, Q, Value
from django.db.models.functions import Concat
from django.utils import timezone

from contactos import validadores
from contactos.historial import fotos_de
from contactos.models import AuditoriaContacto, Contacto, Correo, Telefono, ruta_de_foto

Accion = AuditoriaContacto.Accion
TURNO_PARA_DOCUMENTOS = 1


class ContactoNoDisponible(Exception):
    """El contacto no existe, u otra persona lo eliminó o restauró mientras tanto."""


class FotoNoDisponible(Exception):
    """La foto no es de este contacto, es la actual o ya se borró."""


class DocumentoOcupado(Exception):
    """Otro contacto vigente del mismo tipo ya tiene el documento. No se puede confirmar."""

    def __init__(self, contactos):
        super().__init__("Documento ocupado")
        self.contactos = contactos


class DocumentoRepetido(Exception):
    """Otros contactos vigentes tienen el mismo documento y falta confirmar que se quiere repetir."""

    def __init__(self, contactos):
        super().__init__("Documento repetido")
        self.contactos = contactos


# --- Limpieza de datos -----------------------------------------------------------------------
# El formulario ya valida para mostrar cada error en su campo. Aquí se repite con las mismas
# funciones para que la regla se cumpla aunque el servicio se llame desde otro lugar.


def _limpiar_datos(datos):
    tipo, tipo_documento = datos["tipo"], datos["tipo_documento"]
    if tipo not in validadores.Tipo.values:
        raise ValidationError("Elige un tipo de contacto.")
    numero = validadores.limpiar_documento(tipo_documento, datos["numero_documento"])
    validadores.validar_documento_para_tipo(tipo, tipo_documento)
    return {
        "nombres": validadores.limpiar_nombre(datos["nombres"]),
        "apellidos": validadores.limpiar_nombre(datos["apellidos"]),
        "tipo": tipo,
        "tipo_documento": tipo_documento,
        "numero_documento": numero,
        "razon_social": validadores.limpiar_razon_social(
            tipo_documento, datos.get("razon_social", "")
        ),
    }


def _limpiar_telefonos(telefonos):
    """Convierte [{"numero", "tipo"}] en {número E.164: {"pais", "tipo"}}."""
    limpios = {}
    for telefono in telefonos:
        numero, pais = validadores.limpiar_telefono(telefono["numero"])
        if numero in limpios:
            raise ValidationError("Hay un teléfono repetido.")
        if telefono["tipo"] not in validadores.TipoTelefono.values:
            raise ValidationError("Indica si el teléfono es móvil o fijo.")
        limpios[numero] = {"pais": pais, "tipo": telefono["tipo"]}
    if not limpios:
        raise ValidationError("Agrega al menos un teléfono.")
    return limpios


def _limpiar_correos(correos):
    limpios = [validadores.limpiar_correo(correo) for correo in correos]
    if len(set(limpios)) < len(limpios):
        raise ValidationError("Hay un correo repetido.")
    if not limpios:
        raise ValidationError("Agrega al menos un correo.")
    return limpios


# --- Documento repetido ----------------------------------------------------------------------


def buscar_ocupados(tipo, tipo_documento, numero, *, contacto=None):
    """Contactos vigentes del mismo tipo con ese documento: impiden guardarlo otra vez.

    `contacto` es el que se está editando.
    """
    ocupados = Contacto.objects.filter(
        tipo__in=validadores.tipos_que_coinciden(tipo),
        tipo_documento=tipo_documento,
        numero_documento=numero,
    )
    return ocupados.exclude(pk=contacto.pk) if contacto else ocupados


def buscar_repetidos(tipo, tipo_documento, numero, *, contacto=None):
    """Contactos vigentes con ese documento o, entre proveedores, uno equivalente (DNI y RUC).

    Con ellos basta confirmar, si antes se comprobó que `buscar_ocupados` no encuentra ninguno.
    `contacto` es el que se está editando: si conserva documento y tipo, no hay nada que advertir.
    """
    if contacto and (contacto.tipo, contacto.tipo_documento, contacto.numero_documento) == (
        tipo,
        tipo_documento,
        numero,
    ):
        return Contacto.objects.none()
    mismo_documento = Q(tipo_documento=tipo_documento, numero_documento=numero)
    proveedores = validadores.tipos_que_coinciden(validadores.Tipo.PROVEEDOR)
    if tipo in proveedores:
        for equivalente in validadores.documentos_equivalentes(tipo_documento, numero):
            mismo_documento |= Q(
                tipo__in=proveedores,
                tipo_documento=equivalente[0],
                numero_documento=equivalente[1],
            )
    repetidos = Contacto.objects.filter(mismo_documento)
    return repetidos.exclude(pk=contacto.pk) if contacto else repetidos


def _comprobar_documento(datos, confirmado, *, contacto=None):
    """Debe llamarse dentro de la transacción que guarda el contacto."""
    # Quien guarde a la vez espera aquí hasta que esta transacción termine, y entonces ya ve su
    # resultado. El número solo identifica este turno de espera.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [TURNO_PARA_DOCUMENTOS])
    documento = datos["tipo"], datos["tipo_documento"], datos["numero_documento"]
    if ocupados := buscar_ocupados(*documento, contacto=contacto):
        raise DocumentoOcupado(ocupados)
    if not confirmado and (repetidos := buscar_repetidos(*documento, contacto=contacto)):
        raise DocumentoRepetido(repetidos)


# --- Piezas compartidas ----------------------------------------------------------------------


@contextmanager
def _foto_guardada(foto):
    """Guarda el archivo y entrega los campos del contacto que lo describen.

    Debe abarcar la transacción: si algo falla, la base de datos deshace sus cambios, pero no puede
    borrar un archivo ya escrito.
    """
    mime = validadores.validar_foto(foto)
    ruta = default_storage.save(ruta_de_foto(Contacto(foto_mime=mime), foto.name), foto)
    try:
        yield {"foto": ruta, "foto_mime": mime, "foto_bytes": foto.size}
    except BaseException:
        default_storage.delete(ruta)
        raise


def _guardar_medios(contacto, telefonos, correos):
    """Deja en el contacto exactamente los teléfonos y correos indicados."""
    contacto.telefonos.exclude(numero__in=telefonos).delete()
    for numero, datos in telefonos.items():
        contacto.telefonos.update_or_create(numero=numero, defaults=datos)
    contacto.correos.exclude(email__in=correos).delete()
    for correo in correos:
        contacto.correos.get_or_create(email=correo)


def estado_completo(contacto):
    """Todos los datos del contacto, en el formato que guarda la auditoría."""
    return {
        "nombres": contacto.nombres,
        "apellidos": contacto.apellidos,
        "tipo": contacto.tipo,
        "tipo_documento": contacto.tipo_documento,
        "numero_documento": contacto.numero_documento,
        "razon_social": contacto.razon_social,
        "foto": contacto.foto.name,
        "foto_mime": contacto.foto_mime,
        "foto_bytes": contacto.foto_bytes,
        "deleted_at": contacto.deleted_at and contacto.deleted_at.isoformat(),
        "telefonos": list(contacto.telefonos.values("numero", "pais", "tipo")),
        "correos": list(contacto.correos.values_list("email", flat=True)),
    }


def _registrar(contacto, accion, *, antes, usuario, ip, foto_borrada=""):
    AuditoriaContacto.objects.create(
        contacto=contacto,
        accion=accion,
        datos_antes=antes,
        datos_despues=estado_completo(contacto),
        usuario=usuario,
        ip=ip,
        foto_borrada=foto_borrada,
    )


def _reservar(contacto_id, contactos=Contacto.objects):
    """Contacto reservado hasta el final de la transacción. Por defecto, solo uno vigente."""
    contacto = contactos.select_for_update().filter(pk=contacto_id).first()
    if contacto is None:
        raise ContactoNoDisponible
    return contacto


def _exigir_cuenta_activa(usuario):
    if not usuario.is_active:
        raise PermissionDenied


# --- Operaciones -----------------------------------------------------------------------------


def crear_contacto(
    *, datos, telefonos, correos, foto, usuario, ip, confirmar_repetido=False
):
    """Crea el contacto con sus teléfonos, correos y foto: se guarda todo o nada.

    Lanza DocumentoOcupado si otro contacto del mismo tipo tiene el documento, y DocumentoRepetido
    si lo tiene uno de otro tipo y no se confirmó.
    """
    _exigir_cuenta_activa(usuario)
    datos = _limpiar_datos(datos)
    telefonos = _limpiar_telefonos(telefonos)
    correos = _limpiar_correos(correos)
    if foto is None:
        raise ValidationError("Selecciona una foto.")

    with _foto_guardada(foto) as datos_foto, transaction.atomic():
        _comprobar_documento(datos, confirmar_repetido)
        contacto = Contacto.objects.create(
            **datos, **datos_foto, created_by=usuario, updated_by=usuario
        )
        _guardar_medios(contacto, telefonos, correos)
        _registrar(contacto, Accion.CREAR, antes=None, usuario=usuario, ip=ip)
    return contacto


def editar_contacto(
    contacto_id, *, datos, telefonos, correos, usuario, ip, foto=None, confirmar_repetido=False
):
    """Guarda todos los cambios o ninguno. Sin `foto`, conserva la actual.

    Solo un administrador puede cambiar el documento. La foto reemplazada no se borra: sigue siendo
    parte del historial.
    """
    _exigir_cuenta_activa(usuario)
    datos = _limpiar_datos(datos)
    telefonos = _limpiar_telefonos(telefonos)
    correos = _limpiar_correos(correos)

    with _foto_guardada(foto) if foto else nullcontext({}) as datos_foto, transaction.atomic():
        contacto = _reservar(contacto_id)
        cambia_el_documento = (contacto.tipo_documento, contacto.numero_documento) != (
            datos["tipo_documento"],
            datos["numero_documento"],
        )
        if cambia_el_documento and not usuario.is_staff:
            raise PermissionDenied
        _comprobar_documento(datos, confirmar_repetido, contacto=contacto)

        antes = estado_completo(contacto)
        for campo, valor in {**datos, **datos_foto, "updated_by": usuario}.items():
            setattr(contacto, campo, valor)
        contacto.save()
        _guardar_medios(contacto, telefonos, correos)
        _registrar(contacto, Accion.EDITAR, antes=antes, usuario=usuario, ip=ip)
    return contacto


def eliminar_contacto(contacto_id, *, usuario, ip):
    """Oculta el contacto sin borrar sus datos. Solo para administradores."""
    _exigir_cuenta_activa(usuario)
    if not usuario.is_staff:
        raise PermissionDenied

    with transaction.atomic():
        contacto = _reservar(contacto_id)
        antes = estado_completo(contacto)
        contacto.deleted_at = timezone.now()
        contacto.updated_by = usuario
        contacto.save()
        _registrar(contacto, Accion.ELIMINAR, antes=antes, usuario=usuario, ip=ip)


def restaurar_contacto(contacto_id, *, usuario, ip, confirmar_repetido=False):
    """Devuelve un contacto eliminado al listado con todos sus datos. Solo para administradores.

    Como al crear, lanza DocumentoOcupado o DocumentoRepetido si otro contacto tiene su documento.
    """
    _exigir_cuenta_activa(usuario)
    if not usuario.is_staff:
        raise PermissionDenied

    with transaction.atomic():
        contacto = _reservar(contacto_id, Contacto.todos.filter(deleted_at__isnull=False))
        documento = {
            "tipo": contacto.tipo,
            "tipo_documento": contacto.tipo_documento,
            "numero_documento": contacto.numero_documento,
        }
        _comprobar_documento(documento, confirmar_repetido)
        antes = estado_completo(contacto)
        contacto.deleted_at = None
        contacto.updated_by = usuario
        contacto.save()
        _registrar(contacto, Accion.RESTAURAR, antes=antes, usuario=usuario, ip=ip)


def borrar_foto_anterior(contacto_id, foto_id, *, usuario, ip):
    """Borra para siempre el archivo de una foto ya reemplazada. Solo para administradores."""
    _exigir_cuenta_activa(usuario)
    if not usuario.is_staff:
        raise PermissionDenied

    with transaction.atomic():
        contacto = _reservar(contacto_id, Contacto.todos)
        foto = fotos_de(contacto).get(foto_id)
        if foto is None or not foto.se_puede_borrar:
            raise FotoNoDisponible
        _registrar(
            contacto,
            Accion.BORRAR_FOTO,
            antes=estado_completo(contacto),
            usuario=usuario,
            ip=ip,
            foto_borrada=foto.ruta,
        )
        # Al final: si el registro falla no se borra nada, y si falla el borrado no queda registro.
        default_storage.delete(foto.ruta)


# --- Búsqueda --------------------------------------------------------------------------------


def buscar_contactos(texto):
    """Contactos vigentes con ese fragmento en algún dato. Sin texto, todos."""
    texto = unicodedata.normalize("NFC", " ".join(texto.split()))
    if not texto:
        return Contacto.objects.all()

    # Repetir los nombres al final permite buscar "rosa quispe" y también "quispe rosa".
    contactos = Contacto.objects.alias(
        nombre_completo=Concat(
            "nombres", Value(" "), "apellidos", Value(" "), "nombres", output_field=CharField()
        )
    )
    coincide = (
        Q(nombre_completo__unaccent__icontains=texto)
        | Q(razon_social__unaccent__icontains=texto)
        | Q(numero_documento__icontains=texto)
        # Exists, y no un JOIN, para que un contacto con dos coincidencias salga una sola vez.
        | Exists(Correo.objects.filter(contacto=OuterRef("pk"), email__unaccent__icontains=texto))
    )
    # Sin separadores puede no quedar nada que buscar, y eso coincidiría con todos los teléfonos.
    if telefono := re.sub(r"[\s().-]", "", texto):
        coincide_telefono = Q(numero__contains=telefono)
        with suppress(ValidationError):
            # Un número completo se busca como se guarda: "01 4567890" está como +5114567890.
            coincide_telefono |= Q(numero=validadores.limpiar_telefono(texto)[0])
        coincide |= Exists(Telefono.objects.filter(coincide_telefono, contacto=OuterRef("pk")))
    return contactos.filter(coincide)
