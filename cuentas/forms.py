from django import forms
from django.contrib.auth.forms import (
    AdminPasswordChangeForm,
    AuthenticationForm,
    BaseUserCreationForm,
)
from django.core.exceptions import ValidationError

from config.ip import obtener_ip
from contactos.forms import BuscarForm, ConEstilo
from contactos.permisos import CODIGOS, Accion, codigo
from contactos.validadores import Tipo
from cuentas import auditoria, services
from cuentas.models import Usuario


class FormularioEntrar(AuthenticationForm):
    """Formulario de Django, pero la decisión la toma `services.autenticar`."""

    # Django llama "username" al campo que identifica la cuenta; aquí es el correo.
    username = forms.EmailField(
        label="Correo",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "autocomplete": "username", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "current-password"}
        ),
    )

    def clean(self):
        correo = self.cleaned_data.get("username")
        contrasena = self.cleaned_data.get("password")
        if correo and contrasena:
            acceso, self.user_cache = services.autenticar(
                correo=correo, contrasena=contrasena, ip=obtener_ip(self.request)
            )
            if acceso is services.Acceso.BLOQUEADA:
                raise ValidationError("Cuenta bloqueada, contacta al administrador.")
            if acceso is services.Acceso.RECHAZADO:
                raise ValidationError("Correo o contraseña incorrectos.")
        return self.cleaned_data


class BuscarCuentaForm(BuscarForm):
    """El buscador de contactos, que además conserva el estado por el que se filtra."""

    estado = forms.ChoiceField(
        choices=Usuario.Estado.choices, required=False, widget=forms.HiddenInput
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["texto"].label = "Buscar usuarios"
        self.fields["texto"].widget.attrs["placeholder"] = "Nombre o correo"


class DatosDeCuenta:
    """Lo que comparten el alta y la edición de una cuenta."""

    class Meta:
        model = Usuario
        fields = ["email", "first_name", "last_name", "is_staff"]
        labels = {"first_name": "Nombres", "last_name": "Apellidos", "is_staff": "Administrador"}
        help_texts = {
            "is_staff": "Puede hacer todo con los contactos, gestionar usuarios y ver la auditoría."
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    def clean_email(self):
        # Antes de comprobar si ya existe, que distingue mayúsculas.
        return self.cleaned_data["email"].lower()


class FormularioAlta(ConEstilo, DatosDeCuenta, BaseUserCreationForm):
    """El formulario de Django ya pide la contraseña dos veces y la valida."""


class FormularioEdicion(ConEstilo, DatosDeCuenta, forms.ModelForm):
    """Solo el correo y el nombre: el rol y el estado se cambian con sus propias acciones."""

    class Meta(DatosDeCuenta.Meta):
        fields = ["email", "first_name", "last_name"]


class FormularioContrasena(ConEstilo, AdminPasswordChangeForm):
    """El de Django, sin la opción de dejar la cuenta sin contraseña."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("usable_password", None)
        self.fields["password1"].required = True
        self.fields["password2"].required = True


class FormularioPermisos(forms.Form):
    """La matriz de permisos: una fila por tipo de contacto y una casilla por acción."""

    permisos = forms.MultipleChoiceField(
        choices=[(codigo, codigo) for codigo in CODIGOS], required=False
    )
    acciones = Accion

    def filas(self):
        marcados = self["permisos"].value() or []
        for tipo in Tipo:
            casillas = [
                {
                    "codigo": codigo(accion, tipo),
                    "etiqueta": f"{accion.label} {tipo.plural.lower()}",
                    "marcada": codigo(accion, tipo) in marcados,
                    "es_ver": accion == Accion.VER,
                }
                for accion in Accion
            ]
            yield {"tipo": tipo, "casillas": casillas}


class ElegirPersona(forms.ModelChoiceField):
    """En la dirección va el número de la cuenta, y no su correo, que es un dato personal."""

    def label_from_instance(self, cuenta):
        nombre = cuenta.get_full_name()
        return f"{nombre} ({cuenta.email})" if nombre else cuenta.email


class FiltrosAuditoria(ConEstilo, forms.Form):
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    usuario = ElegirPersona(
        queryset=None, label="Hecho por", required=False, empty_label="Cualquier persona"
    )
    accion = forms.ChoiceField(label="Acción", required=False)

    def __init__(self, *args, pestana, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["usuario"].queryset = auditoria.autores(pestana)
        if acciones := auditoria.acciones(pestana):
            self.fields["accion"].choices = [("", "Cualquier acción"), *acciones]
        else:
            del self.fields["accion"]

    def clean(self):
        datos = super().clean()
        desde, hasta = datos.get("desde"), datos.get("hasta")
        if desde and hasta and desde > hasta:
            self.add_error("hasta", "Debe ser igual o posterior a la fecha de inicio.")
        return datos
