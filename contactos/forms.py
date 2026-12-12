"""Formularios de contactos: limpian la entrada y muestran cada error junto a su campo."""
from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseFormSet, formset_factory
from django.utils.functional import cached_property

from contactos import prefijos, validadores
from contactos.models import Contacto


class ConEstilo:
    """Añade a cada campo la clase de Bootstrap que le corresponde."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = self._clase(campo.widget)
            # Django lo pone en algunos. Al volver con errores, quitaría el foco del primero (app.js).
            campo.widget.attrs.pop("autofocus", None)

    @staticmethod
    def _clase(control):
        if isinstance(control, forms.CheckboxInput):
            return "form-check-input"
        return "form-select" if isinstance(control, forms.Select) else "form-control"


class ContactoForm(ConEstilo, forms.ModelForm):
    # FileField y no ImageField, que rechaza por la extensión: aquí solo cuenta el contenido.
    foto = forms.FileField(
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="JPG, PNG o WebP de hasta 2 MB.",
        error_messages={"required": "Selecciona una foto.", "empty": "El archivo está vacío."},
    )

    class Meta:
        model = Contacto
        fields = [
            "nombres",
            "apellidos",
            "dni",
            "foto",
        ]
        error_messages = {"dni": {"max_length": "El DNI tiene 8 dígitos."}}
        widgets = {
            "dni": forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"}),
        }

    def __init__(self, *args, tipo, puede_cambiar_dni=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.tipo = tipo
        self.puede_cambiar_dni = puede_cambiar_dni
        if not puede_cambiar_dni:
            # La pantalla no envía este campo: se completa con el del contacto. Si alguien lo envía a
            # mano con otro valor, llega al servicio, que rechaza toda la edición.
            self.fields["dni"].required = False

    def clean_nombres(self):
        return validadores.limpiar_nombre(self.cleaned_data["nombres"])

    def clean_apellidos(self):
        return validadores.limpiar_nombre(self.cleaned_data["apellidos"])

    def clean_dni(self):
        dni = self.cleaned_data["dni"]
        if not dni and not self.puede_cambiar_dni:
            return self.instance.dni
        return validadores.limpiar_dni(dni)

    def clean_foto(self):
        if self.foto_nueva:
            validadores.validar_foto(self.foto_nueva)
        return self.cleaned_data["foto"]

    def clean(self):
        # La pantalla no envía el tipo. Ignorar uno distinto, enviado a mano, guardaría el resto y
        # haría creer que cambió.
        if self.data.get("tipo", self.tipo) != self.tipo:
            raise ValidationError("El tipo de un contacto no se puede cambiar.")
        return super().clean()

    @property
    def foto_nueva(self):
        """Archivo elegido ahora, o None si se conserva la foto actual."""
        return self.files.get("foto")

    @property
    def hay_que_elegir_la_foto_otra_vez(self):
        """El navegador no conserva el archivo elegido cuando el formulario vuelve con errores."""
        return self.foto_nueva is not None


class BuscarForm(forms.Form):
    # Alcanza para el dato más largo que se puede buscar, un correo.
    texto = forms.CharField(
        label="Buscar contactos",
        required=False,
        max_length=254,
        widget=forms.TextInput(
            attrs={
                "type": "search",
                "class": "form-control",
                "placeholder": "Nombre, DNI, teléfono o correo",
                "autocomplete": "off",
            }
        ),
    )


class TelefonoForm(ConEstilo, forms.Form):
    pais = forms.ChoiceField(
        label="Prefijo", choices=prefijos.OPCIONES, initial=prefijos.PERU, required=False
    )
    numero = forms.CharField(
        label="Número",
        max_length=40,
        widget=forms.TextInput(attrs={"type": "tel", "placeholder": "987 654 321"}),
    )
    # El valor inicial evita que una fila añadida y sin llenar cuente como modificada.
    tipo = forms.ChoiceField(
        choices=validadores.TipoTelefono.choices, initial=validadores.TipoTelefono.MOVIL
    )

    @cached_property
    def changed_data(self):
        """Django ignora una fila añadida que no cambió. El prefijo solo, sin número, no la llena."""
        return [campo for campo in super().changed_data if campo != "pais"]

    def clean(self):
        """El número se comprueba al final porque depende del país y de la clase."""
        datos = super().clean()
        if "numero" in datos:
            try:
                datos["numero"], _ = validadores.limpiar_telefono(
                    datos["numero"], pais=datos.get("pais"), tipo=datos.get("tipo")
                )
            except ValidationError as error:
                self.add_error("numero", error)
        return datos


class CorreoForm(ConEstilo, forms.Form):
    email = forms.EmailField(label="Correo")

    def clean_email(self):
        return validadores.limpiar_correo(self.cleaned_data["email"])


class FilasSinRepetir(BaseFormSet):
    """Conjunto de filas que exige al menos una y marca la que repite un valor anterior."""

    campo = None
    mensaje_minimo = None
    mensaje_repetido = None

    def __init__(self, *args, **kwargs):
        mensajes = {"too_few_forms": self.mensaje_minimo}
        super().__init__(*args, error_messages=mensajes, **kwargs)

    def filas_vigentes(self):
        """Formularios llenos y no marcados para quitar."""
        return [f for f in self.forms if f not in self.deleted_forms and f.cleaned_data]

    def clean(self):
        vistos = set()
        for fila in self.forms:
            datos = getattr(fila, "cleaned_data", {})
            if datos.get("DELETE"):
                continue
            valor = datos.get(self.campo)
            if valor in vistos:
                fila.add_error(self.campo, self.mensaje_repetido)
            elif valor:
                vistos.add(valor)


class FilasTelefono(FilasSinRepetir):
    campo = "numero"
    mensaje_minimo = "Agrega al menos un teléfono."
    mensaje_repetido = "Este teléfono está repetido."

    def valores(self):
        return [
            {"numero": f.cleaned_data["numero"], "tipo": f.cleaned_data["tipo"]}
            for f in self.filas_vigentes()
        ]


class FilasCorreo(FilasSinRepetir):
    campo = "email"
    mensaje_minimo = "Agrega al menos un correo."
    mensaje_repetido = "Este correo está repetido."

    def valores(self):
        return [f.cleaned_data["email"] for f in self.filas_vigentes()]


_OPCIONES = {"extra": 0, "min_num": 1, "validate_min": True, "can_delete": True}
TelefonoFormSet = formset_factory(TelefonoForm, formset=FilasTelefono, **_OPCIONES)
CorreoFormSet = formset_factory(CorreoForm, formset=FilasCorreo, **_OPCIONES)
