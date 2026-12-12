from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from config.ip import obtener_ip
from cuentas import services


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
