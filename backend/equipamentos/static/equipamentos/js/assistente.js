(() => {
    const root = document.querySelector('[data-assistant]');
    if (!root) return;

    const toggle = root.querySelector('[data-assistant-toggle]');
    const close = root.querySelector('[data-assistant-close]');
    const panel = root.querySelector('[data-assistant-panel]');
    const messages = root.querySelector('[data-assistant-messages]');
    const form = root.querySelector('[data-assistant-form]');
    const input = form?.querySelector('input');
    const suggestions = root.querySelector('[data-assistant-suggestions]');
    if (!toggle || !close || !panel || !messages || !form || !input || !suggestions) return;

    const normalized = (text) => text
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLocaleLowerCase('pt-BR');

    const respostas = [
        {
            termos: ['inventario', 'consultar ferramenta', 'buscar ferramenta', 'pesquisar'],
            texto: 'No painel operacional, use a busca por código, nome, patrimônio, localização ou responsável. Você também pode filtrar por situação e categoria. O acesso ao inventário exige uma conta autorizada.',
        },
        {
            termos: ['cadastrar', 'adicionar ferramenta', 'novo ativo'],
            texto: 'Acesse Administração e entre em Ferramentas → Adicionar ferramenta. Após salvar o cadastro, o sistema gera um QR Code. É necessário ter uma conta e permissão no Admin.',
        },
        {
            termos: ['retirada', 'retirar', 'emprestimo', 'emprestar'],
            texto: 'Localize uma ferramenta disponível, confira os dados, informe responsável e setor de destino e selecione Registrar retirada. O sistema atualiza o status e cria o histórico da movimentação.',
        },
        {
            termos: ['devolucao', 'devolver'],
            texto: 'Localize a ferramenta emprestada e selecione Registrar devolução. A movimentação em aberto é encerrada e o ativo retorna ao Almoxarifado Central.',
        },
        {
            termos: ['qr', 'camera', 'codigo'],
            texto: 'Permita o uso da câmera para ler o QR Code ou informe o código manualmente. A câmera exige HTTPS (ou localhost) e permissão do navegador; a busca digitada é uma alternativa.',
        },
        {
            termos: ['documentacao', 'guia', 'manual'],
            texto: 'A documentação reúne arquitetura, dados, fluxos, acessos, integração e limites do protótipo. Use o link Documentação no menu.',
        },
        {
            termos: ['seguranca', 'token', 'senha', 'privacidade', 'dados'],
            texto: 'Use apenas uma conta autorizada e nunca compartilhe senha ou token. Esta demonstração não é homologada para dados corporativos. Consulte o administrador antes de inserir informações reais.',
        },
        {
            termos: ['ia', 'inteligencia artificial', 'assistente'],
            texto: 'Este assistente é apenas uma demonstração local com respostas predefinidas. Não usa um modelo generativo, não consulta o inventário e não envia mensagens a serviços externos.',
        },
    ];

    const adicionarMensagem = (texto, tipo) => {
        const mensagem = document.createElement('div');
        mensagem.className = `assistant-message assistant-message-${tipo}`;
        mensagem.textContent = texto;
        messages.append(mensagem);
        messages.scrollTop = messages.scrollHeight;
    };

    const responder = (pergunta) => {
        const perguntaNormalizada = normalized(pergunta);
        const resposta = respostas.find(({ termos }) =>
            termos.some((termo) => perguntaNormalizada.includes(normalized(termo))),
        );
        adicionarMensagem(
            resposta?.texto
                ?? 'Ainda não tenho uma resposta para essa pergunta. Consulte a Documentação ou fale com o responsável pelo sistema. Não inclua informações pessoais ou internas nesta demonstração.',
            'bot',
        );
    };

    const abrir = () => {
        panel.hidden = false;
        toggle.setAttribute('aria-expanded', 'true');
        input.focus();
    };

    const fechar = () => {
        panel.hidden = true;
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus();
    };

    toggle.addEventListener('click', () => panel.hidden ? abrir() : fechar());
    close.addEventListener('click', fechar);
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        const pergunta = input.value.trim();
        if (!pergunta) return;
        adicionarMensagem(pergunta, 'user');
        input.value = '';
        suggestions.hidden = true;
        responder(pergunta);
    });

    suggestions.addEventListener('click', (event) => {
        const button = event.target.closest('button');
        if (!button) return;
        adicionarMensagem(button.textContent, 'user');
        suggestions.hidden = true;
        responder(button.textContent);
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !panel.hidden) fechar();
    });
})();
