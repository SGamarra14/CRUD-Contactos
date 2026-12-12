// Comportamiento común: avisos, nombres de los iconos, fotos que no cargan y la ventana.

// --- Avisos ------------------------------------------------------------------------------------
// Los de éxito se cierran solos; los de error, no.

const avisos = document.getElementById("avisos");

function mostrarAviso(aviso) {
  avisos.append(aviso);
  tabler.Toast.getOrCreateInstance(aviso).show();
  aviso.addEventListener("hidden.bs.toast", () => aviso.remove());
}

function avisar(texto, nivel) {
  const modelo = document.querySelector(`template[data-aviso="${nivel}"]`);
  const aviso = modelo.content.firstElementChild.cloneNode(true);
  // Como texto, nunca como HTML: puede incluir datos escritos por alguien.
  aviso.querySelector("[data-texto]").textContent = texto;
  mostrarAviso(aviso);
}

// Los que ya venían en la página se quitan y se vuelven a poner: un lector de pantalla solo anuncia
// lo que aparece después de cargarla.
for (const aviso of [...avisos.children]) {
  aviso.remove();
  mostrarAviso(aviso);
}

document.body.addEventListener("aviso", ({ detail }) => avisar(detail.texto, detail.nivel));

const ERRORES = {
  403: "No se pudo completar: no tienes permiso o la página caducó. Vuelve a cargarla.",
  404: "Esto no existe o ya no está disponible. Vuelve a cargar la página.",
};
document.body.addEventListener("htmx:responseError", ({ detail }) => {
  avisar(ERRORES[detail.xhr.status] ?? "Ocurrió un error. No se guardó ningún cambio.", "danger");
});
document.body.addEventListener("htmx:sendError", () => {
  avisar("No hay conexión con el servidor. Inténtalo otra vez.", "danger");
});

// --- Nombres de los iconos ----------------------------------------------------------------------
// Un solo tooltip para toda la página: sirve también para lo que se carga después.

new tabler.Tooltip(document.body, { selector: '[data-bs-toggle="tooltip"]' });

// --- Fotos que no cargan ------------------------------------------------------------------------
// Detrás están las iniciales.

document.addEventListener(
  "error",
  ({ target }) => {
    if (target.matches?.("img[data-foto]")) target.remove();
  },
  true,
);
for (const foto of document.querySelectorAll("img[data-foto]")) {
  if (foto.complete && !foto.naturalWidth) foto.remove();
}

// La foto elegida se muestra antes de guardarla.
document.addEventListener("change", ({ target }) => {
  if (!target.matches('input[type="file"]') || !target.files.length) return;
  const vista = target.closest("form").querySelector("[data-vista-previa]");
  vista.src = URL.createObjectURL(target.files[0]);
  vista.alt = "Foto elegida";
  vista.hidden = false;
});

// --- Ventana ------------------------------------------------------------------------------------
// Tabler atrapa el foco y la cierra con Escape. Aquí: abrirla, proteger lo escrito y devolver el foco.

function prepararVentana(ventana) {
  const contenido = document.getElementById("ventana-contenido");
  const dialogo = tabler.Modal.getOrCreateInstance(ventana);
  const abierta = () => ventana.classList.contains("show");
  let abridor = null;
  let hayCambios = false;

  function enfocar() {
    const conError = [...contenido.querySelectorAll('[aria-invalid="true"]')];
    // Una fila quitada sigue en el formulario, oculta.
    const primero = conError.find((campo) => campo.checkVisibility());
    (primero ?? document.getElementById("ventana-titulo"))?.focus();
  }

  // Con un selector y no con el elemento, porque al refrescar la vista se reemplaza por otro igual.
  function devolverFoco() {
    const origen = abridor && document.querySelector(abridor);
    const titulo = document.querySelector("#vista h1");
    // Un título solo puede recibir el foco si se le permite.
    titulo.tabIndex = -1;
    (origen ?? titulo).focus();
  }

  document.body.addEventListener("htmx:beforeRequest", ({ detail }) => {
    if (detail.target === contenido && !ventana.contains(detail.elt)) {
      // De un menú se recuerda el botón que lo abre: el enlace queda oculto y puede desaparecer.
      const menu = detail.elt.closest(".dropdown")?.querySelector("button");
      abridor = menu ? `#${menu.id}` : `#vista a[href="${detail.elt.getAttribute("href")}"]`;
    }
  });

  contenido.addEventListener("htmx:afterSwap", ({ detail }) => {
    // 422 es el mismo formulario con errores: lo escrito sigue sin guardarse.
    if (detail.xhr.status !== 422) hayCambios = false;
    dialogo.show();
    enfocar();
  });
  ventana.addEventListener("shown.bs.modal", enfocar);

  for (const evento of ["input", "change"]) {
    ventana.addEventListener(evento, () => (hayCambios = true));
  }
  ventana.addEventListener("hide.bs.modal", (evento) => {
    if (hayCambios && !confirm("Hay cambios sin guardar. ¿Cerrar y perderlos?")) {
      evento.preventDefault();
    }
  });
  ventana.addEventListener("click", (evento) => {
    if (!evento.target.closest("[data-cancelar]")) return;
    evento.preventDefault();
    dialogo.hide();
  });
  document.body.addEventListener("ventana-cerrar", () => {
    hayCambios = false;
    dialogo.hide();
  });
  ventana.addEventListener("hidden.bs.modal", () => {
    contenido.replaceChildren();
    hayCambios = false;
    devolverFoco();
  });

  // La vista se refresca después de guardar, antes o después de que la ventana termine de cerrarse.
  document.body.addEventListener("htmx:load", ({ target }) => {
    if (target.id !== "vista") return;
    for (const nombre of document.querySelectorAll(".tooltip")) nombre.remove();
    if (!abierta() && document.activeElement === document.body) devolverFoco();
  });
}

// Las páginas de error no tienen ventana.
const ventana = document.getElementById("ventana");
if (ventana) prepararVentana(ventana);
