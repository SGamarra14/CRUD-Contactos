def obtener_ip(request):
    """IP de quien hace la petición, para la auditoría.

    No se usa X-Forwarded-For porque cualquiera puede falsificarla. Detrás de un proxy, habría que
    confiar solo en la cabecera que ponga ese proxy.
    """
    return request.META["REMOTE_ADDR"]
