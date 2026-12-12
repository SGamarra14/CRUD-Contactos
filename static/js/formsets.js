// Agrega y quita filas de teléfonos y correos. Django cuenta las filas con el campo TOTAL_FORMS
// e ignora las que llevan marcado DELETE; por eso una fila quitada se oculta en lugar de borrarse.
function ocultar(fila) {
  fila.hidden = true;
  // Un campo oculto con un valor inválido impediría enviar el formulario sin explicar por qué.
  for (const campo of fila.querySelectorAll('input:not([name$="-DELETE"]), select')) {
    campo.disabled = true;
  }
}

for (const grupo of document.querySelectorAll("[data-filas]")) {
  const lista = grupo.querySelector("[data-lista]");
  const plantilla = grupo.querySelector("template");
  const total = grupo.querySelector('input[name$="-TOTAL_FORMS"]');

  // Al volver con errores, las filas ya quitadas deben seguir ocultas.
  for (const fila of lista.querySelectorAll("[data-fila]")) {
    if (fila.querySelector('input[name$="-DELETE"]').checked) ocultar(fila);
  }

  grupo.querySelector("[data-agregar]").addEventListener("click", () => {
    lista.insertAdjacentHTML("beforeend", plantilla.innerHTML.replaceAll("__prefix__", total.value));
    total.value = Number(total.value) + 1;
    lista.lastElementChild.querySelector("input").focus();
  });

  lista.addEventListener("click", (evento) => {
    if (!evento.target.matches("[data-quitar]")) return;
    const fila = evento.target.closest("[data-fila]");
    fila.querySelector('input[name$="-DELETE"]').checked = true;
    ocultar(fila);
  });
}
