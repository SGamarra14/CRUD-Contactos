"""Formularios de contactos: limpian la entrada y muestran cada error junto a su campo."""
from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseFormSet, formset_factory

from contactos import validadores
from contactos.models import Contacto


class ConEstilo:
    """Añade a cada campo la clase de Bootstrap que le corresponde."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            es_lista = isinstance(campo.widget, forms.Select)
            campo.widget.attrs["class"] = "form-select" if es_lista else "form-control"


class ContactoForm(ConEstilo, forms.ModelForm):
    # FileField y no ImageField, que rechaza por la extensión: aquí solo cuenta el contenido.
    foto = forms.FileField(
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="JPG, PNG o WebP de hasta 2 MB.",
        error_messages={"required": "Selecciona una foto.", "empty": "El archivo está vacío."},
    )

    # Lo envía la casilla de la advertencia; su valor es el documento que se confirmó.
    confirmar_repetido = forms.CharField(required=False)

    class Meta:
        model = Contacto
        fields = [
            "nombres",
            "apellidos",
            "tipo",
            "tipo_documento",
            "numero_documento",
            "razon_social",
            "foto",
        ]
        help_texts = {"razon_social": "Obligatoria con RUC."}
        widgets = {
            "numero_documento": forms.TextInput(
                attrs={"inputmode": "numeric", "autocomplete": "off"}
            ),
        }

    def clean_nombres(self):
        return validadores.limpiar_nombre(self.cleaned_data["nombres"])

    def clean_apellidos(self):
        return validadores.limpiar_nombre(self.cleaned_data["apellidos"])

    def clean_foto(self):
        validadores.validar_foto(self.cleaned_data["foto"])
        return self.cleaned_data["foto"]

    def clean(self):
        datos = super().clean()
        tipo, tipo_documento = datos.get("tipo"), datos.get("tipo_documento")
        if tipo_documento and "numero_documento" in datos:
            self._limpiar(
                "numero_documento",
                validadores.limpiar_documento,
                tipo_documento,
                datos["numero_documento"],
            )
        if tipo and tipo_documento:
            try:
                validadores.validar_documento_para_tipo(tipo, tipo_documento)
            except ValidationError as error:
                self.add_error("tipo_documento", error)
        if tipo_documento and "razon_social" in datos:
            self._limpiar(
                "razon_social",
                validadores.limpiar_razon_social,
                tipo_documento,
                datos["razon_social"],
            )
        return datos

    def _limpiar(self, campo, validador, *valores):
        """Aplica un validador que depende de varios campos y asocia el error a uno de ellos."""
        try:
            self.cleaned_data[campo] = validador(*valores)
        except ValidationError as error:
            self.add_error(campo, error)

    @property
    def repetido_confirmado(self):
        """Confirmar un documento y luego cambiarlo no vale como confirmación del nuevo."""
        datos = self.cleaned_data
        return datos["confirmar_repetido"] == validadores.clave_documento(
            datos["tipo_documento"], datos["numero_documento"]
        )

    @property
    def hay_que_elegir_la_foto_otra_vez(self):
        """El navegador no conserva el archivo elegido cuando el formulario vuelve con errores."""
        return self.is_bound and "foto" in self.files


class ComprobarDocumentoForm(forms.Form):
    """Lo que envía la pantalla mientras se llena el formulario."""

    tipo_documento = forms.ChoiceField(choices=validadores.TipoDocumento.choices)
    numero_documento = forms.CharField()
    # El contacto que se está editando, si lo hay.
    contacto = forms.ModelChoiceField(Contacto.objects, required=False)

    def clean(self):
        datos = super().clean()
        if "tipo_documento" in datos and "numero_documento" in datos:
            datos["numero_documento"] = validadores.limpiar_documento(
                datos["tipo_documento"], datos["numero_documento"]
            )
        return datos


class TelefonoForm(ConEstilo, forms.Form):
    numero = forms.CharField(
        label="Número",
        max_length=40,
        widget=forms.TextInput(attrs={"type": "tel", "placeholder": "987 654 321"}),
    )
    # El valor inicial evita que una fila añadida y sin llenar cuente como modificada.
    tipo = forms.ChoiceField(
        choices=validadores.TipoTelefono.choices, initial=validadores.TipoTelefono.MOVIL
    )

    def clean_numero(self):
        numero, _ = validadores.limpiar_telefono(self.cleaned_data["numero"])
        return numero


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
            if fila in self.deleted_forms:
                continue
            valor = getattr(fila, "cleaned_data", {}).get(self.campo)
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
