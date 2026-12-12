// Agrega y quita filas de teléfonos y correos. Django cuenta las filas con el campo TOTAL_FORMS
// e ignora las que llevan marcado DELETE; por eso una fila quitada se oculta en lugar de borrarse.
// Escucha en todo el documento porque el formulario puede llegar después, dentro de una ventana.

function agregar(grupo) {
  const lista = grupo.querySelector("[data-lista]");
  const total = grupo.querySelector('input[name$="-TOTAL_FORMS"]');
  const plantilla = grupo.querySelector("template").innerHTML;
  lista.insertAdjacentHTML("beforeend", plantilla.replaceAll("__prefix__", total.value));
  total.value = Number(total.value) + 1;
  lista.lastElementChild.querySelector("input").focus();
  return total;
}

function quitar(fila) {
  // Un campo oculto con un valor inválido se rechazaría sin que nadie vea por qué.
  for (const campo of fila.querySelectorAll('input:not([name$="-DELETE"]), select')) {
    campo.disabled = true;
  }
  const marca = fila.querySelector('input[name$="-DELETE"]');
  marca.checked = true;
  fila.closest("[data-filas]").querySelector("[data-agregar]").focus();
  return marca;
}

document.addEventListener("click", ({ target }) => {
  const boton = target.closest("[data-agregar], [data-quitar]");
  if (!boton) return;
  const campo = boton.matches("[data-agregar]")
    ? agregar(boton.closest("[data-filas]"))
    : quitar(boton.closest("[data-fila]"));
  // Cambiar un campo por código no avisa a nadie, y la ventana necesita saber que hay cambios.
  campo.dispatchEvent(new Event("change", { bubbles: true }));
});
