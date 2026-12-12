// Avisos: se quitan y se vuelven a poner al cargar, porque un lector de pantalla solo anuncia lo que
// aparece después de abrir la página. Los de éxito se cierran solos; los de error, no.
const avisos = document.getElementById("avisos");

function mostrarAviso(aviso) {
  avisos.append(aviso);
  tabler.Toast.getOrCreateInstance(aviso).show();
  aviso.addEventListener("hidden.bs.toast", () => aviso.remove());
}

for (const aviso of [...avisos.children]) {
  aviso.remove();
  mostrarAviso(aviso);
}

for (const boton of document.querySelectorAll('[data-bs-toggle="tooltip"]')) {
  tabler.Tooltip.getOrCreateInstance(boton);
}
