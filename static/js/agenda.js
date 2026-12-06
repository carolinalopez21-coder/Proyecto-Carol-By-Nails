document.addEventListener("DOMContentLoaded", () => {
    const fechaInput = document.getElementById("fecha");
    const servicioSelect = document.getElementById("servicio_id");
    const infoServicio = document.getElementById("info-servicio");

    if (fechaInput) {
        const hoy = new Date();
        const yyyy = hoy.getFullYear();
        const mm = String(hoy.getMonth() + 1).padStart(2, "0");
        const dd = String(hoy.getDate()).padStart(2, "0");
        fechaInput.min = `${yyyy}-${mm}-${dd}`;
    }

    function actualizarResumenServicio() {
        if (!servicioSelect || !infoServicio) return;
        const opcion = servicioSelect.options[servicioSelect.selectedIndex];
        if (!opcion || !opcion.value) {
            infoServicio.textContent = "";
            return;
        }
        const duracion = opcion.getAttribute("data-duracion");
        const precio = Number(opcion.getAttribute("data-precio") || 0).toLocaleString("es-CO");
        infoServicio.textContent = `Tiempo estimado en agenda: ${duracion} minutos · Valor: $${precio}`;
    }

    if (servicioSelect) {
        servicioSelect.addEventListener("change", actualizarResumenServicio);
        actualizarResumenServicio();
    }
});
