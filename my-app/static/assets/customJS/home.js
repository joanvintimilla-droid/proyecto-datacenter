const loaderOut = document.querySelector("#loader-out");
let loaderTimer = null;

function ocultarLoader() {
  if (!loaderOut) return;
  clearTimeout(loaderTimer);
  loaderOut.classList.add("hide");
  setTimeout(function () {
    if (loaderOut.classList.contains("hide")) loaderOut.style.display = "none";
  }, 450);
}

function mostrarLoader() {
  if (!loaderOut) return;
  loaderOut.style.display = "flex";
  void loaderOut.offsetWidth; // fuerza el repintado para que la transición funcione
  loaderOut.classList.remove("hide");
  // por si la acción termina en una descarga y la página no cambia
  clearTimeout(loaderTimer);
  loaderTimer = setTimeout(ocultarLoader, 15000);
}

// se oculta cuando la página terminó de cargar (con un tope por si algún recurso externo se demora)
if (document.readyState === "complete") ocultarLoader();
else window.addEventListener("load", ocultarLoader);
setTimeout(ocultarLoader, 3500);
window.addEventListener("pageshow", function (e) { if (e.persisted) ocultarLoader(); });

// vuelve a aparecer al enviar un formulario (ej. iniciar sesión) o al cambiar de sección del menú
document.addEventListener("submit", function (e) {
  if (!e.defaultPrevented) mostrarLoader();
});
document.addEventListener("click", function (e) {
  var a = e.target.closest && e.target.closest("#layout-menu a.menu-link[href]");
  if (!a || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey) return;
  var href = a.getAttribute("href");
  if (a.target === "_blank" || !href || href.charAt(0) === "#" || href.indexOf("javascript") === 0) return;
  mostrarLoader();
});

function eliminarEmpleado(id_empleado, foto_empleado) {
  if (confirm("¿Estas seguro que deseas Eliminar el empleado?")) {
    let url = `/borrar-empleado/${id_empleado}/${foto_empleado}`;
    if (url) {
      window.location.href = url;
    }
  }
}
