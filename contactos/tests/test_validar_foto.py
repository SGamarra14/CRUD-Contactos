from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from PIL import Image

from contactos.tests.utiles import bytes_de_imagen, foto
from contactos.validadores import BYTES_MAXIMOS_FOTO, validar_foto


class FotoTests(SimpleTestCase):
    def assertRechazada(self, archivo, mensaje="no es una foto"):
        with self.assertRaisesMessage(ValidationError, mensaje):
            validar_foto(archivo)

    def test_acepta_los_formatos_permitidos_por_su_contenido(self):
        tipos = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
        for formato, mime in tipos.items():
            with self.subTest(formato=formato):
                archivo = foto(bytes_de_imagen(formato), nombre="cualquiera.txt")
                self.assertEqual(validar_foto(archivo), mime)

    def test_acepta_el_jpeg_con_varias_imagenes_de_algunos_telefonos(self):
        otra = Image.new("RGB", (20, 20), "red")
        contenido = bytes_de_imagen("MPO", save_all=True, append_images=[otra])
        self.assertEqual(validar_foto(foto(contenido)), "image/jpeg")

    def test_deja_el_archivo_listo_para_guardarse(self):
        archivo = foto()
        validar_foto(archivo)
        self.assertEqual(archivo.read(), bytes_de_imagen())

    def test_rechaza_una_extension_falsa(self):
        self.assertRechazada(foto(b"esto es texto", nombre="foto.jpg"))
        self.assertRechazada(foto(b"<svg xmlns='http://www.w3.org/2000/svg'/>", "foto.png"))
        self.assertRechazada(foto(b"", nombre="foto.jpg"))

    def test_rechaza_otros_formatos_de_imagen(self):
        self.assertRechazada(foto(bytes_de_imagen("GIF"), nombre="foto.jpg"))

    def test_rechaza_una_imagen_cortada(self):
        for formato in ("JPEG", "PNG", "WEBP"):
            with self.subTest(formato=formato):
                contenido = bytes_de_imagen(formato)
                self.assertRechazada(foto(contenido[: len(contenido) // 2]))

    def test_acepta_2_mb_exactos_y_rechaza_un_byte_mas(self):
        # Los bytes después del final de un JPEG no lo invalidan.
        exacta = bytes_de_imagen().ljust(BYTES_MAXIMOS_FOTO, b"\0")
        self.assertEqual(validar_foto(foto(exacta)), "image/jpeg")
        self.assertRechazada(foto(exacta + b"\0"), "más de 2 MB")

    def test_rechaza_una_imagen_desproporcionada(self):
        with patch.object(Image, "MAX_IMAGE_PIXELS", 20 * 20 - 1):
            self.assertRechazada(foto())
