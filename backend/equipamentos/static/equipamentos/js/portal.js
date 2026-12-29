(() => {
    "use strict";

    /**
     * Inicializa o botão de voltar ao topo.
     */
    function inicializarBotaoTopo() {
        const button = document.querySelector("[data-scroll-top]");

        // Não executa se o botão não existir na página.
        if (!button) {
            return;
        }

        /**
         * Controla a visibilidade do botão.
         */
        function atualizarVisibilidade() {
            const deveExibir = window.scrollY >= 280;

            button.hidden = !deveExibir;
        }

        /**
         * Retorna a página ao início.
         */
        function voltarAoTopo() {
            const movimentoReduzido = window.matchMedia(
                "(prefers-reduced-motion: reduce)"
            ).matches;

            window.scrollTo({
                top: 0,
                left: 0,
                behavior: movimentoReduzido ? "auto" : "smooth"
            });
        }

        // Monitora a rolagem da página.
        window.addEventListener(
            "scroll",
            atualizarVisibilidade,
            { passive: true }
        );

        // Monitora alterações no tamanho da janela.
        window.addEventListener(
            "resize",
            atualizarVisibilidade
        );

        // Executa o retorno ao topo ao clicar.
        button.addEventListener(
            "click",
            voltarAoTopo
        );

        // Define a visibilidade inicial.
        atualizarVisibilidade();
    }

    /**
     * Aguarda o carregamento do documento.
     */
    function iniciarPortal() {
        inicializarBotaoTopo();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            iniciarPortal,
            { once: true }
        );
    } else {
        iniciarPortal();
    }

})();