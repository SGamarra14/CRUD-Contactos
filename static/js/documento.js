// Mientras se llena el formulario, avisa si el documento ya pertenece a otro contacto. Que se pueda
// repetir depende del tipo de contacto, así que también se comprueba al cambiarlo. Es solo una
// ayuda: el servidor hace la misma comprobación al guardar.
const advertencia = document.getElementById("advertencia");
const formulario = advertencia.closest("form");
const tipoContacto = formulario.elements.tipo;
const tipo = formulario.elements.tipo_documento;
const numero = formulario.elements.numero_documento;
const razonSocial = document.getElementById("razon-social");
let ultimaConsulta = 0;

async function comprobar() {
  const consulta = ++ultimaConsulta;
  // Al cambiar el documento o el tipo, una confirmación anterior deja de valer.
  advertencia.replaceChildren();
  if (!tipoContacto.value || !tipo.value || !numero.value) return;

  // Por POST, para que el documento no quede en la dirección ni en el historial.
  const datos = new FormData();
  datos.set("csrfmiddlewaretoken", formulario.elements.csrfmiddlewaretoken.value);
  datos.set("tipo", tipoContacto.value);
  datos.set("tipo_documento", tipo.value);
  datos.set("numero_documento", numero.value);
  datos.set("contacto", advertencia.dataset.contacto);
  try {
    const respuesta = await fetch(advertencia.dataset.url, { method: "POST", body: datos });
    // Si mientras tanto cambió el documento, esta respuesta ya no corresponde. Si la sesión caducó,
    // el servidor redirige al inicio de sesión.
    if (consulta !== ultimaConsulta || !respuesta.ok || respuesta.redirected) return;
    advertencia.innerHTML = await respuesta.text();
  } catch {
    // Sin conexión no se puede avisar ahora; lo hará el servidor al guardar.
  }
}

function adaptarCampos() {
  razonSocial.hidden = tipo.value !== "ruc";
  // En un teléfono, teclado de números salvo para el pasaporte, que puede llevar letras.
  numero.inputMode = tipo.value === "pasaporte" ? "text" : "numeric";
}

if (tipo && numero) {
  tipoContacto.addEventListener("change", comprobar);
  tipo.addEventListener("change", comprobar);
  numero.addEventListener("change", comprobar);
  tipo.addEventListener("change", adaptarCampos);
  adaptarCampos();
  // Si la página vuelve con errores, la advertencia del documento ya escrito debe seguir visible.
  if (!advertencia.querySelector("input")) comprobar();
}
