
(() => {
    "use strict";

    const root = document.querySelector("[data-assistant]");

    if (!root) return;

    const toggle = root.querySelector("[data-assistant-toggle]");
    const close = root.querySelector("[data-assistant-close]");
    const panel = root.querySelector("[data-assistant-panel]");
    const messages = root.querySelector("[data-assistant-messages]");
    const form = root.querySelector("[data-assistant-form]");
    const input = form?.querySelector("input");
    const suggestions = root.querySelector("[data-assistant-suggestions]");
    const welcome = root.querySelector("[data-assistant-welcome]");

    if (
        !toggle ||
        !close ||
        !panel ||
        !messages ||
        !form ||
        !input ||
        !suggestions
    ) {
        return;
    }

    /* ======================================================
       1. SAUDAÇÃO AUTOMÁTICA
       ====================================================== */

    function obterSaudacao() {
        const hora = new Date().getHours();

        if (hora >= 5 && hora < 12) {
            return "Bom dia";
        }

        if (hora >= 12 && hora < 18) {
            return "Boa tarde";
        }

        return "Boa noite";
    }

    function atualizarMensagemInicial() {
        if (!welcome) return;

        const saudacao = obterSaudacao();

        welcome.textContent =
            `${saudacao}! Seja bem-vindo ao CTG AssetTrack. ` +
            "O que você está precisando hoje? " +
            "Posso ajudar com informações sobre o painel, " +
            "inventário, ferramentas, QR Code e movimentações.";
    }

    atualizarMensagemInicial();

    /* ======================================================
       2. NORMALIZAÇÃO DE TEXTO
       ====================================================== */

    const normalized = (text) => text
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLocaleLowerCase("pt-BR")
        .trim();

    /* ======================================================
       3. RESPOSTAS DO ASSISTENTE
       ====================================================== */

    const respostas = [
        {
            termos: [
                "bom dia",
                "boa tarde",
                "boa noite",
                "ola",
                "oi",
                "e ai",
                "tudo bem",
            ],

            texto: () =>
                `${obterSaudacao()}! Tudo bem? ` +
                "Estou aqui para ajudar você. " +
                "O que gostaria de consultar no CTG AssetTrack?",
        },

        {
            termos: [
                "obrigado",
                "obrigada",
                "agradeco",
                "valeu",
                "muito obrigado",
                "muito obrigada",
            ],

            texto: "Por nada! Fico feliz em ajudar. Se tiver outra dúvida, pode perguntar.",
        },

        {
            termos: [
                "inventario",
                "consultar ferramenta",
                "buscar ferramenta",
                "pesquisar",
            ],

            texto:
                "No painel operacional, use a busca por código, nome, patrimônio, " +
                "localização ou responsável. Você também pode filtrar por situação " +
                "e categoria. O acesso ao inventário exige uma conta autorizada.",
        },

        {
            termos: [
                "cadastrar",
                "adicionar ferramenta",
                "novo ativo",
            ],

            texto:
                "Acesse Administração e entre em Ferramentas → Adicionar ferramenta. " +
                "Após salvar o cadastro, o sistema gera um QR Code. " +
                "É necessário ter uma conta e permissão no Admin.",
        },

        {
            termos: [
                "retirada",
                "retirar",
                "emprestimo",
                "emprestar",
            ],

            texto:
                "Localize uma ferramenta disponível, confira os dados, informe " +
                "responsável e setor de destino e selecione Registrar retirada. " +
                "O sistema atualiza o status e cria o histórico da movimentação.",
        },

        {
            termos: [
                "devolucao",
                "devolver",
            ],

            texto:
                "Localize a ferramenta emprestada e selecione Registrar devolução. " +
                "A movimentação em aberto é encerrada e o ativo retorna ao " +
                "Almoxarifado Central.",
        },

        {
            termos: [
                "qr code",
                "qr",
                "camera",
                "codigo",
            ],

            texto:
                "Permita o uso da câmera para ler o QR Code ou informe o código " +
                "manualmente. A câmera exige HTTPS (ou localhost) e permissão " +
                "do navegador; a busca digitada é uma alternativa.",
        },

        {
            termos: [
                "documentacao",
                "guia",
                "manual",
            ],

            texto:
                "A documentação reúne arquitetura, dados, fluxos, acessos, " +
                "integração e limites do protótipo. Use o link Documentação no menu.",
        },

        {
            termos: [
                "seguranca",
                "token",
                "senha",
                "privacidade",
                "dados",
            ],

            texto:
                "Use apenas uma conta autorizada e nunca compartilhe senha ou token. " +
                "Esta demonstração não é homologada para dados corporativos. " +
                "Consulte o administrador antes de inserir informações reais.",
        },

        {
            termos: [
                "ia",
                "inteligencia artificial",
                "assistente",
            ],

            texto:
                "Este assistente é uma demonstração local com respostas predefinidas. " +
                "Não usa um modelo generativo, não consulta o inventário e não " +
                "envia mensagens a serviços externos.",
        },
    ];

    /* ======================================================
       4. ADICIONAR MENSAGENS
       ====================================================== */

    const adicionarMensagem = (texto, tipo) => {
        const mensagem = document.createElement("div");

        mensagem.className =
            `assistant-message assistant-message-${tipo}`;

        mensagem.textContent = texto;

        messages.append(mensagem);

        messages.scrollTop = messages.scrollHeight;
    };

    /* ======================================================
       5. PROCESSAR PERGUNTAS
       ====================================================== */

    const responder = (pergunta) => {
        const perguntaNormalizada = normalized(pergunta);

        const resposta = respostas.find(({ termos }) =>
            termos.some((termo) =>
                perguntaNormalizada.includes(normalized(termo))
            )
        );

        const textoResposta = resposta
            ? (
                typeof resposta.texto === "function"
                    ? resposta.texto()
                    : resposta.texto
            )
            : (
                "Ainda não tenho uma resposta para essa pergunta. " +
                "Consulte a Documentação ou fale com o responsável pelo sistema. " +
                "Não inclua informações pessoais ou internas nesta demonstração."
            );

        adicionarMensagem(textoResposta, "bot");
    };

    /* ======================================================
       6. ABRIR E FECHAR ASSISTENTE
       ====================================================== */

    const abrir = () => {
        panel.hidden = false;

        toggle.setAttribute("aria-expanded", "true");

        input.focus();
    };

    const fechar = () => {
        panel.hidden = true;

        toggle.setAttribute("aria-expanded", "false");

        toggle.focus();
    };

    toggle.addEventListener("click", () => {
        if (panel.hidden) {
            abrir();
        } else {
            fechar();
        }
    });

    close.addEventListener("click", fechar);

    /* ======================================================
       7. ENVIO DE PERGUNTAS
       ====================================================== */

    form.addEventListener("submit", (event) => {
        event.preventDefault();

        const pergunta = input.value.trim();

        if (!pergunta) return;

        adicionarMensagem(pergunta, "user");

        input.value = "";

        suggestions.hidden = true;

        responder(pergunta);
    });

    /* ======================================================
       8. PERGUNTAS SUGERIDAS
       ====================================================== */

    suggestions.addEventListener("click", (event) => {
        const button = event.target.closest("button");

        if (!button) return;

        const pergunta = button.textContent.trim();

        adicionarMensagem(pergunta, "user");

        suggestions.hidden = true;

        responder(pergunta);
    });

    /* ======================================================
       9. FECHAR COM ESC
       ====================================================== */

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !panel.hidden) {
            fechar();
        }
    });

})();
