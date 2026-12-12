// Mientras se llena el formulario, avisa si el DNI ya pertenece a otro contacto. Que se pueda
// repetir depende del tipo de contacto, así que también se comprueba al cambiarlo. Es solo una
// ayuda: el servidor hace la misma comprobación al guardar.
const advertencia = document.getElementById("advertencia");
const formulario = advertencia.closest("form");
const tipo = formulario.elements.tipo;
const dni = formulario.elements.dni;
let ultimaConsulta = 0;

async function comprobar() {
  const consulta = ++ultimaConsulta;
  // Al cambiar el DNI o el tipo, una confirmación anterior deja de valer.
  advertencia.replaceChildren();
  if (!tipo.value || !dni.value) return;

  // Por POST, para que el DNI no quede en la dirección ni en el historial.
  const datos = new FormData();
  datos.set("csrfmiddlewaretoken", formulario.elements.csrfmiddlewaretoken.value);
  datos.set("tipo", tipo.value);
  datos.set("dni", dni.value);
  datos.set("contacto", advertencia.dataset.contacto);
  try {
    const respuesta = await fetch(advertencia.dataset.url, { method: "POST", body: datos });
    // Si mientras tanto cambió el DNI, esta respuesta ya no corresponde. Si la sesión caducó,
    // el servidor redirige al inicio de sesión.
    if (consulta !== ultimaConsulta || !respuesta.ok || respuesta.redirected) return;
    advertencia.innerHTML = await respuesta.text();
  } catch {
    // Sin conexión no se puede avisar ahora; lo hará el servidor al guardar.
  }
}

// Solo un administrador puede editar el DNI de un contacto ya creado: a otros no se les muestra.
if (dni) {
  tipo.addEventListener("change", comprobar);
  dni.addEventListener("change", comprobar);
  // Si la página vuelve con errores, la advertencia del DNI ya escrito debe seguir visible.
  if (!advertencia.querySelector("input")) comprobar();
}
