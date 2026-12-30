
(() => {
    // ========================================================
    // ELEMENTOS DO LEITOR
    // ========================================================

    const reader = document.getElementById('reader');
    const cameraSelect = document.getElementById('camera-select');
    const cameraToggle = document.getElementById('camera-toggle');
    const readerMessage = document.getElementById('reader-message');

    const workflow = document.getElementById('qr-workflow');

    const colaboradorStatus = document.getElementById(
        'qr-colaborador-status'
    );

    const colaboradorNome = document.getElementById(
        'qr-colaborador-nome'
    );

    const ferramentaStatus = document.getElementById(
        'qr-ferramenta-status'
    );

    const ferramentaNome = document.getElementById(
        'qr-ferramenta-nome'
    );

    const workflowMessage = document.getElementById(
        'qr-workflow-message'
    );

    const identificadorInput = document.getElementById(
        'identificador-qr'
    );

    const retiradaForm = document.getElementById(
        'retirada-form'
    );

    const retiradaColaboradorNome = document.getElementById(
        'retirada-colaborador-nome'
    );

    const confirmarRetirada = document.getElementById(
        'confirmar-retirada'
    );

    // ========================================================
    // BOTÃO DE LEITURA DO QR CODE DO COLABORADOR
    // ========================================================

    const iniciarLeituraColaborador = document.getElementById(
        'iniciar-leitura-colaborador'
    );

    // ========================================================
    // LEITOR E IDENTIFICAÇÃO POR QR CODE
    // ========================================================

    if (
        reader &&
        cameraSelect &&
        cameraToggle &&
        readerMessage
    ) {
        let scanner = null;
        let cameras = [];

        let isScanning = false;
        let cameraOperationInProgress = false;
        let processingQRCode = false;

        // Recupera o estado enviado pelo Django.
        const identificacaoConcluida =
            workflow?.dataset.identificacaoConcluida === 'true';

        // Recupera o UUID quando a página é carregada
        // após a identificação da ferramenta.
        let identificadorAtual =
            identificadorInput?.value || '';

        let colaboradorIdentificado = Boolean(
            identificadorAtual
        );

        let ferramentaIdentificada =
            identificacaoConcluida;

        // Não reinicia a identificação quando o Django
        // já confirmou as duas etapas.
        let etapaAtual = identificacaoConcluida
            ? 'concluido'
            : colaboradorIdentificado
                ? 'ferramenta'
                : 'colaborador';

        let ultimoQRCode = '';
        let ultimoQRCodeTime = 0;

        // ====================================================
        // MENSAGENS
        // ====================================================

        const showReaderMessage = (message) => {
            readerMessage.textContent = message;
            readerMessage.hidden = !message;
        };

        const showWorkflowMessage = (message) => {
            if (!workflowMessage) return;

            workflowMessage.textContent = message;
            workflowMessage.hidden = !message;
        };

        // ====================================================
        // SEGURANÇA DA CÂMERA
        // ====================================================

        const isSecureCameraContext = () => (
            window.isSecureContext ||
            [
                'localhost',
                '127.0.0.1',
                '::1'
            ].includes(window.location.hostname)
        );

        // ====================================================
        // CARREGAR CÂMERAS
        // ====================================================

        const loadCameras = async () => {
            if (typeof Html5Qrcode === 'undefined') {
                throw new Error(
                    'A biblioteca de leitura não foi carregada.'
                );
            }

            if (
                !navigator.mediaDevices ||
                !navigator.mediaDevices.getUserMedia
            ) {
                throw new Error(
                    'Este navegador não oferece acesso à câmera.'
                );
            }

            cameras = await Html5Qrcode.getCameras();

            if (!cameras.length) {
                throw new Error(
                    'Nenhuma câmera foi encontrada.'
                );
            }

            const cameraAnterior = cameraSelect.value;

            cameraSelect.replaceChildren();

            cameras.forEach((camera, index) => {
                const option = document.createElement('option');

                option.value = camera.id;

                option.textContent = (
                    camera.label || `Câmera ${index + 1}`
                );

                cameraSelect.append(option);
            });

            const cameraDisponivel = cameras.some(
                camera => camera.id === cameraAnterior
            );

            if (cameraDisponivel) {
                cameraSelect.value = cameraAnterior;
            }

            cameraSelect.disabled = false;
        };

        // ====================================================
        // IDENTIFICAR COLABORADOR
        // ====================================================

        const identificarColaborador = async (decodedText) => {
            const match = decodedText.match(
                /^COLABORADOR:([0-9a-f-]{36})$/i
            );

            if (!match) {
                showWorkflowMessage(
                    'QR Code inválido para esta etapa. Leia o QR Code do colaborador.'
                );

                return false;
            }

            const identificador = match[1];

            if (colaboradorIdentificado) {
                return true;
            }

            showWorkflowMessage(
                'Validando identificação do colaborador...'
            );

            const apiUrl = workflow?.dataset.apiColaborador;

            if (!apiUrl) {
                throw new Error(
                    'Endereço da API de colaboradores não configurado.'
                );
            }

            const url = new URL(
                apiUrl,
                window.location.origin
            );

            url.searchParams.set(
                'identificador',
                identificador
            );

            const response = await fetch(url, {
                method: 'GET',

                headers: {
                    'Accept': 'application/json'
                },

                credentials: 'same-origin',
                cache: 'no-store'
            });

            const resultado = await response.json();

            if (!response.ok || !resultado.encontrado) {
                throw new Error(
                    resultado.erro ||
                    'Não foi possível identificar o colaborador.'
                );
            }

            // Guarda o UUID independentemente da existência
            // do formulário de retirada nesta página.
            identificadorAtual = resultado.identificador;

            if (identificadorInput) {
                identificadorInput.value =
                    identificadorAtual;
            }

            colaboradorIdentificado = true;
            etapaAtual = 'ferramenta';

            if (colaboradorStatus) {
                colaboradorStatus.textContent =
                    'Colaborador identificado com sucesso.';
            }

            if (colaboradorNome) {
                colaboradorNome.textContent =
                    resultado.nome;

                colaboradorNome.hidden = false;
            }

            if (retiradaColaboradorNome) {
                retiradaColaboradorNome.textContent =
                    resultado.nome;
            }

            if (ferramentaStatus) {
                ferramentaStatus.textContent =
                    'Agora aproxime o QR Code da ferramenta.';
            }

            showWorkflowMessage(
                'Colaborador identificado. Leia agora o QR Code da ferramenta.'
            );

            return true;
        };

        // ====================================================
        // IDENTIFICAR FERRAMENTA
        // ====================================================

        const identificarFerramenta = (decodedText) => {
            const match = decodedText.match(
                /\bID:\s*([^|]+)/i
            );

            if (!match) {
                showWorkflowMessage(
                    'QR Code inválido para esta etapa. Leia o QR Code da ferramenta.'
                );

                return false;
            }

            const codigo = match[1].trim();

            if (!codigo) {
                showWorkflowMessage(
                    'Não foi possível identificar o código da ferramenta.'
                );

                return false;
            }

            if (!identificadorAtual) {
                throw new Error(
                    'O identificador do colaborador não foi encontrado. Reinicie a identificação.'
                );
            }

            ferramentaIdentificada = true;

            if (ferramentaStatus) {
                ferramentaStatus.textContent =
                    'Ferramenta identificada com sucesso.';
            }

            if (ferramentaNome) {
                ferramentaNome.textContent =
                    `Código: ${codigo}`;

                ferramentaNome.hidden = false;
            }

            showWorkflowMessage(
                'Identificação concluída. Carregando os dados da ferramenta...'
            );

            // Envia os dois identificadores ao Django.
            // O servidor recupera os registros e renderiza
            // novamente a página com os dados confirmados.
            const url = new URL(
                workflow.dataset.scannerUrl,
                window.location.origin
            );

            url.searchParams.set('codigo', codigo);

            url.searchParams.set(
                'identificador_qr',
                identificadorAtual
            );

            window.location.assign(url);

            return true;
        };

        // ====================================================
        // PROCESSAR LEITURA
        // ====================================================

        const handleScanSuccess = async (decodedText) => {
            console.log('QR CODE DETECTADO:', decodedText);

            if (
                processingQRCode ||
                !isScanning ||
                etapaAtual === 'concluido'
            ) {
                return;
            }
            const agora = Date.now();

            if (
                decodedText === ultimoQRCode &&
                agora - ultimoQRCodeTime < 2000
            ) {
                return;
            }

            ultimoQRCode = decodedText;
            ultimoQRCodeTime = agora;

            processingQRCode = true;

            try {
                if (etapaAtual === 'colaborador') {
                    await identificarColaborador(decodedText);

                } else if (etapaAtual === 'ferramenta') {

                    if (!colaboradorIdentificado) {
                        throw new Error(
                            'Identifique primeiro o colaborador.'
                        );
                    }

                    identificarFerramenta(decodedText);
                }

            } catch (error) {
                console.error(
                    'Erro ao processar QR Code:',
                    error
                );

                showWorkflowMessage(
                    error.message ||
                    'Não foi possível processar o QR Code.'
                );

            } finally {
                processingQRCode = false;
            }
        };

        // ====================================================
        // PARAR LEITURA
        // ====================================================

        const stopReading = async () => {
            if (!scanner || !isScanning) return;

            cameraOperationInProgress = true;
            cameraToggle.disabled = true;

            try {
                await scanner.stop();
                await scanner.clear();

                isScanning = false;

                cameraToggle.textContent =
                    'Iniciar leitura';

                showReaderMessage('');

            } catch (error) {
                console.error(
                    'Não foi possível encerrar a leitura do QR Code:',
                    error
                );

                showReaderMessage(
                    'Não foi possível parar a câmera. Atualize a página e tente novamente.'
                );

            } finally {
                cameraOperationInProgress = false;
                cameraToggle.disabled = false;
            }
        };

        // ====================================================
        // INICIAR LEITURA
        // ====================================================

        const startReading = async () => {
            if (
                cameraOperationInProgress ||
                isScanning
            ) {
                return;
            }

            // Se o Django já confirmou as duas etapas,
            // não permite iniciar uma nova identificação
            // acidentalmente.
            if (etapaAtual === 'concluido') {
                showWorkflowMessage(
                    'Identificação já concluída. Confira os dados e confirme a retirada.'
                );

                return;
            }

            if (!isSecureCameraContext()) {
                showReaderMessage(
                    'A câmera exige conexão segura (HTTPS). Você ainda pode buscar pelo código manualmente.'
                );

                return;
            }

            cameraOperationInProgress = true;
            cameraToggle.disabled = true;

            try {
                await loadCameras();

                if (!scanner) {
                    scanner = new Html5Qrcode(
                        reader.id
                    );
                }

                await scanner.start(
                    cameraSelect.value,

                    {
                        fps: 10,

                        qrbox: (width, height) => {
                            const size = Math.min(
                                Math.floor(
                                    Math.min(width, height) * 0.8
                                ),
                                260
                            );

                            return {
                                width: size,
                                height: size
                            };
                        }
                    },

                    handleScanSuccess,

                    () => { }
                );

                isScanning = true;

                cameraToggle.textContent =
                    'Parar leitura';

                showReaderMessage('');

                if (etapaAtual === 'colaborador') {
                    showWorkflowMessage(
                        'Etapa 1: leia o QR Code do colaborador.'
                    );

                } else if (etapaAtual === 'ferramenta') {
                    showWorkflowMessage(
                        'Etapa 2: leia o QR Code da ferramenta.'
                    );
                }

            } catch (error) {
                console.error(
                    'Não foi possível iniciar a leitura do QR Code:',
                    error
                );

                showReaderMessage(
                    error.message ||
                    'Não foi possível acessar a câmera. Verifique a permissão do navegador e tente novamente.'
                );

            } finally {
                cameraOperationInProgress = false;
                cameraToggle.disabled = false;
            }
        };

        // ====================================================
        // EVENTOS DA CÂMERA
        // ====================================================

        cameraToggle.addEventListener('click', () => {
            if (isScanning) {
                stopReading();
            } else {
                startReading();
            }
        });

        cameraSelect.addEventListener(
            'change',
            async () => {
                if (!isScanning) return;

                await stopReading();
                await startReading();
            }
        );
        // ====================================================
        // ATALHO PARA IDENTIFICAR COLABORADOR
        // ====================================================

        if (iniciarLeituraColaborador) {
            iniciarLeituraColaborador.addEventListener(
                'click',
                async () => {

                    // Leva o operador até o leitor.
                    reader.scrollIntoView({
                        behavior: 'smooth',
                        block: 'center'
                    });

                    // Evita iniciar uma nova leitura se a câmera
                    // já estiver funcionando.
                    if (!isScanning && !cameraOperationInProgress) {
                        await startReading();
                    }

                }
            );
        }

        // ====================================================
        // ESTADO INICIAL DA PÁGINA
        // ====================================================

        if (!isSecureCameraContext()) {
            showReaderMessage(
                'A câmera exige conexão segura (HTTPS). Você ainda pode buscar pelo código manualmente.'
            );
        }

        if (identificacaoConcluida) {
            // O Django já recuperou o colaborador e a ferramenta.
            // Mantém o estado concluído após o redirecionamento.
            etapaAtual = 'concluido';

            colaboradorIdentificado = true;
            ferramentaIdentificada = true;

            cameraToggle.disabled = true;
            cameraToggle.textContent = 'Identificação concluída';

            showWorkflowMessage(
                'Identificação concluída. Confira os dados e informe o setor de destino.'
            );

        } else if (colaboradorIdentificado) {
            // Estado intermediário, caso exista UUID recuperado.
            etapaAtual = 'ferramenta';

            showWorkflowMessage(
                'Colaborador identificado. Leia agora o QR Code da ferramenta.'
            );
        }

        // ====================================================
        // CONFIRMAR RETIRADA
        // ====================================================

        if (retiradaForm) {
            retiradaForm.addEventListener(
                'submit',
                (event) => {
                    if (
                        !colaboradorIdentificado ||
                        !ferramentaIdentificada ||
                        !identificadorAtual
                    ) {
                        event.preventDefault();

                        showWorkflowMessage(
                            'É necessário identificar o colaborador e a ferramenta antes de confirmar.'
                        );

                        return;
                    }

                    // Garante que o UUID guardado também
                    // esteja no campo enviado ao Django.
                    identificadorInput.value =
                        identificadorAtual;

                    if (isScanning) {
                        stopReading();
                    }
                }
            );
        }
    }

    // ========================================================
    // FILTROS DO INVENTÁRIO
    // ========================================================

    const filterForm = document.querySelector(
        '[data-filter-form]'
    );

    if (filterForm) {
        const searchInput = filterForm.querySelector(
            '[data-filter-search]'
        );

        const categorySelect = filterForm.querySelector(
            '[data-filter-category]'
        );

        let searchTimeout;

        const submitFilters = () => {
            window.clearTimeout(searchTimeout);

            filterForm.requestSubmit();
        };

        if (searchInput) {
            searchInput.addEventListener(
                'input',
                () => {
                    window.clearTimeout(searchTimeout);

                    searchTimeout = window.setTimeout(
                        submitFilters,
                        350
                    );
                }
            );
        }

        if (categorySelect) {
            categorySelect.addEventListener(
                'change',
                submitFilters
            );
        }
    }
})();
