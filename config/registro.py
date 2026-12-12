"""Formato de los logs: ninguna excepción puede filtrar datos personales."""
import logging
import traceback


class FormateadorSinDatos(logging.Formatter):
    """Registra el tipo de cada excepción y dónde ocurrió, pero no su mensaje.

    Cuando PostgreSQL rechaza una fila, el mensaje incluye los valores rechazados: documento,
    teléfonos o correos.
    """

    def formatException(self, exc_info):
        error = exc_info[1]
        partes = []
        while error is not None:
            lineas = "".join(traceback.format_tb(error.__traceback__))
            partes.append(f"{lineas}{type(error).__name__} (mensaje omitido)")
            # Igual que Python: primero la causa explícita y, si no hay, el error que se atendía.
            contexto = None if error.__suppress_context__ else error.__context__
            error = error.__cause__ or contexto
        return "\nOriginado por:\n".join(partes)
