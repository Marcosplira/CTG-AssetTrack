(() => {
    "use strict";

    function inicializarBotaoTopo() {
        const button = document.querySelector("[data-scroll-top]");

        if (!button) {
            return;
        }

        function atualizarVisibilidade() {
            button.hidden = window.scrollY < 280;
        }

        function voltarAoTopo() {
            const movimentoReduzido = window.matchMedia(
                "(prefers-reduced-motion: reduce)"
            ).matches;

            window.scrollTo({
                top: 0,
                behavior: movimentoReduzido ? "auto" : "smooth",
            });
        }

        window.addEventListener(
            "scroll",
            atualizarVisibilidade,
            { passive: true }
        );

        button.addEventListener("click", voltarAoTopo);

        atualizarVisibilidade();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            inicializarBotaoTopo
        );
    } else {
        inicializarBotaoTopo();
    }
})();