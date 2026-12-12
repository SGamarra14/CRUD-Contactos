// En cada fila de la matriz, marcar una acción marca también "ver", y desmarcar "ver" desmarca las
// acciones. Es solo una ayuda: el servidor rechaza una acción sin "ver".
for (const fila of document.querySelectorAll("#matriz tbody tr")) {
  const ver = fila.querySelector("[data-ver]");
  const acciones = fila.querySelectorAll("input:not([data-ver])");

  ver.addEventListener("change", () => {
    if (ver.checked) return;
    for (const accion of acciones) accion.checked = false;
  });
  for (const accion of acciones) {
    accion.addEventListener("change", () => {
      if (accion.checked) ver.checked = true;
    });
  }
}
