(() => {
    "use strict";

    const enlaces = Array.from(
        document.querySelectorAll('.resultado__lateral a[href^="#"]')
    );

    if (!enlaces.length) return;

    const indicador = document.querySelector(
        ".resultado__lateral-check"
    );

    function seleccionar(id, desplazar = false) {
        const enlace = enlaces.find(
            item => item.hash === "#" + id
        );

        const destino = document.getElementById(id);

        if (!enlace || !destino) return;

        enlaces.forEach(item => {
            item.classList.remove("resultado__lateral-activa");
            item.removeAttribute("aria-current");

            const panel = document.getElementById(
                item.hash.slice(1)
            );

            if (panel) {
                panel.classList.remove("resultado__seccion-activa");
            }
        });

        enlace.classList.add("resultado__lateral-activa");
        enlace.setAttribute("aria-current", "location");

        if (indicador) {
            enlace.appendChild(indicador);
        }

        destino.classList.add("resultado__seccion-activa");

        if (desplazar) {
            destino.scrollIntoView({
                behavior: window.matchMedia(
                    "(prefers-reduced-motion: reduce)"
                ).matches ? "instant" : "smooth",
                block: "nearest",
                inline: "nearest"
            });
        }
    }

    enlaces.forEach(enlace => {
        enlace.addEventListener("click", evento => {
            if (evento.ctrlKey || evento.metaKey ||
                evento.shiftKey || evento.altKey) return;

            evento.preventDefault();

            if (location.hash !== enlace.hash) {
                history.pushState(null, "", enlace.hash);
            }

            seleccionar(enlace.hash.slice(1), true);
        });
    });

    window.addEventListener("hashchange", () => {
        seleccionar(location.hash.slice(1) || "desenlace", true);
    });

    const inicial = enlaces.find(
        item => item.hash === location.hash
    );

    seleccionar(inicial ? inicial.hash.slice(1) : "desenlace");
})();