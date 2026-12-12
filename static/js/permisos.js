// En cada fila de la matriz, activar una acción activa también "ver", y desactivar "ver" desactiva las
// acciones. Es solo una ayuda: el servidor rechaza una acción sin "ver".
// Se escucha en todo el documento porque la matriz puede llegar después, en una ventana.
document.addEventListener("change", ({ target }) => {
  const fila = target.closest("#matriz tbody tr");
  if (!fila) return;
  const ver = fila.querySelector("[data-ver]");
  if (target !== ver) {
    if (target.checked) ver.checked = true;
  } else if (!ver.checked) {
    for (const accion of fila.querySelectorAll("input")) accion.checked = false;
  }
});
