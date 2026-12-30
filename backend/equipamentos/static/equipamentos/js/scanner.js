(() => {
    // ========================================================
    // ELEMENTOS DO LEITOR
    // ========================================================

    const reader = document.getElementById('reader');
    const cameraSelect = document.getElementById('camera-select');
    const cameraToggle = document.getElementById('camera-toggle');
    const readerMessage = document.getElementById('reader-message');

    const workflow = document.getElementById('qr-workflow');
    const stepColaborador = document.getElementById('qr-step-colaborador');
    const stepFerramenta = document.getElementById('qr-step-ferramenta');

    const colaboradorStatus = document.getElementById('qr-colaborador-status');
    const colaboradorNome = document.getElementById('qr-colaborador-nome');
    const ferramentaStatus = document.getElementById('qr-ferramenta-status');
    const ferramentaNome = document.getElementById('qr-ferramenta-nome');
    const workflowMessage = document.getElementById('qr-workflow-message');

    const identificadorInput = document.getElementById('identificador-qr');
    const retiradaForm = document.getElementById('retirada-form');
    const retiradaColaboradorNome = document.getElementById('retirada-colaborador-nome');
    const confirmarRetirada = document.getElementById('confirmar-retirada');
    const iniciarLeituraColaborador = document.getElementById('iniciar-leitura-colaborador');

    // ========================================================
    // LEITOR E IDENTIFICAÇÃO POR QR CODE
    // ========================================================

    if (reader && cameraSelect && cameraToggle && readerMessage) {
        let scanner = null;
        let cameras = [];

        let isScanning = false;
        let cameraOperationInProgress = false;
        let processingQRCode = false;

        const CAMERA_STORAGE_KEY = 'assettrack_last_camera_id';

        const identificacaoConcluida =
            workflow?.dataset.identificacaoConcluida === 'true';

        let identificadorAtual = identificadorInput?.value || '';
        let colaboradorIdentificado = Boolean(identificadorAtual);
        let ferramentaIdentificada = identificacaoConcluida;

        let etapaAtual = identificacaoConcluida
            ? 'concluido'
            : colaboradorIdentificado
                ? 'ferramenta'
                : 'colaborador';

        let ultimoQRCode = '';
        let ultimoQRCodeTime = 0;

        // ====================================================
        // ATUALIZAR VISUAL DAS ETAPAS (1 E 2)
        // ====================================================

        const atualizarEtapasVisuais = () => {
            if (!stepColaborador || !stepFerramenta) return;

            const num1 = stepColaborador.querySelector('.qr-step-number');
            const num2 = stepFerramenta.querySelector('.qr-step-number');

            stepColaborador.classList.remove('is-active', 'is-done');
            stepFerramenta.classList.remove('is-active', 'is-done');

            if (etapaAtual === 'colaborador') {
                stepColaborador.classList.add('is-active');
                if (num1) num1.textContent = '1';
                if (num2) num2.textContent = '2';
            } else if (etapaAtual === 'ferramenta') {
                stepColaborador.classList.add('is-done');
                stepFerramenta.classList.add('is-active');
                if (num1) num1.textContent = '✓';
                if (num2) num2.textContent = '2';
            } else if (etapaAtual === 'concluido') {
                stepColaborador.classList.add('is-done');
                stepFerramenta.classList.add('is-done');
                if (num1) num1.textContent = '✓';
                if (num2) num2.textContent = '✓';
            }
        };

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
            ['localhost', '127.0.0.1', '::1'].includes(window.location.hostname)
        );

        // ====================================================
        // CARREGAR CÂMERAS
        // ====================================================

        const loadCameras = async () => {
            if (typeof Html5Qrcode === 'undefined') {
                throw new Error('A biblioteca de leitura não foi carregada.');
            }

            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                throw new Error('Este navegador não oferece acesso à câmera.');
            }

            cameras = await Html5Qrcode.getCameras();

            if (!cameras.length) {
                throw new Error('Nenhuma câmera foi encontrada.');
            }

            const cameraSalva = cameraSelect.value || localStorage.getItem(CAMERA_STORAGE_KEY);
            cameraSelect.replaceChildren();

            cameras.forEach((camera, index) => {
                const option = document.createElement('option');
                option.value = camera.id;
                option.textContent = camera.label || `Câmera ${index + 1}`;
                cameraSelect.append(option);
            });

            if (cameraSalva && cameras.some(cam => cam.id === cameraSalva)) {
                cameraSelect.value = cameraSalva;
            }

            cameraSelect.disabled = false;
        };

        // ====================================================
        // IDENTIFICAR COLABORADOR
        // ====================================================

        const identificarColaborador = async (decodedText) => {
            const match = decodedText.match(/^COLABORADOR:([0-9a-f-]{36})$/i);

            if (!match) {
                showWorkflowMessage('QR Code inválido. Aproxime o QR Code do crachá do colaborador.');
                return false;
            }

            const identificador = match[1];
            if (colaboradorIdentificado) return true;

            showWorkflowMessage('Validando colaborador...');

            const apiUrl = workflow?.dataset.apiColaborador;
            if (!apiUrl) {
                throw new Error('Endereço da API de colaboradores não configurado.');
            }

            const url = new URL(apiUrl, window.location.origin);
            url.searchParams.set('identificador', identificador);

            const response = await fetch(url, {
                method: 'GET',
                headers: { 'Accept': 'application/json' },
                credentials: 'same-origin',
                cache: 'no-store'
            });

            const resultado = await response.json();

            if (!response.ok || !resultado.encontrado) {
                throw new Error(resultado.erro || 'Não foi possível identificar o colaborador.');
            }

            identificadorAtual = resultado.identificador;
            if (identificadorInput) {
                identificadorInput.value = identificadorAtual;
            }

            colaboradorIdentificado = true;
            etapaAtual = 'ferramenta';
            atualizarEtapasVisuais();

            if (colaboradorStatus) {
                colaboradorStatus.textContent = 'Identificado com sucesso.';
            }
            if (colaboradorNome) {
                colaboradorNome.textContent = resultado.nome;
                colaboradorNome.hidden = false;
            }
            if (retiradaColaboradorNome) {
                retiradaColaboradorNome.textContent = resultado.nome;
            }
            if (ferramentaStatus) {
                ferramentaStatus.textContent = 'Aproxime o QR Code da ferramenta.';
            }

            showWorkflowMessage(`✓ Colaborador ${resultado.nome} identificado. Leia a ferramenta.`);
            return true;
        };

        // ====================================================
        // IDENTIFICAR FERRAMENTA
        // ====================================================

        const identificarFerramenta = (decodedText) => {
            const match = decodedText.match(/\bID:\s*([^|]+)/i);

            if (!match) {
                showWorkflowMessage('QR Code inválido. Aproxime a etiqueta QR Code da ferramenta.');
                return false;
            }

            const codigo = match[1].trim();
            if (!codigo) {
                showWorkflowMessage('Não foi possível ler o código da ferramenta.');
                return false;
            }

            if (!identificadorAtual) {
                throw new Error('Identificador do colaborador perdido. Reinicie a leitura.');
            }

            ferramentaIdentificada = true;
            etapaAtual = 'concluido';
            atualizarEtapasVisuais();

            if (ferramentaStatus) {
                ferramentaStatus.textContent = 'Identificada com sucesso.';
            }
            if (ferramentaNome) {
                ferramentaNome.textContent = `Código: ${codigo}`;
                ferramentaNome.hidden = false;
            }

            showWorkflowMessage('✓ Leitura concluída! Carregando ativo...');

            const url = new URL(workflow.dataset.scannerUrl, window.location.origin);
            url.searchParams.set('codigo', codigo);
            url.searchParams.set('identificador_qr', identificadorAtual);

            window.location.assign(url);
            return true;
        };

        // ====================================================
        // PROCESSAR LEITURA
        // ====================================================
        const handleScanSuccess = async (decodedText) => {
            if (processingQRCode || !isScanning || etapaAtual === 'concluido') {
                return;
            }
            const agora = Date.now();
            if (decodedText === ultimoQRCode && agora - ultimoQRCodeTime < 2000) {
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
                        throw new Error('Identifique primeiro o colaborador.');
                    }
                    identificarFerramenta(decodedText);
                }
            } catch (error) {
                console.error('Erro ao processar QR Code:', error);
                showWorkflowMessage(error.message || 'Não foi possível processar o QR Code.');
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
                cameraToggle.textContent = 'Iniciar leitura';
                cameraToggle.classList.remove('is-scanning');
                cameraToggle.style.backgroundColor = '';
                cameraToggle.style.borderColor = '';
                showReaderMessage('');
            } catch (error) {
                console.error('Erro ao encerrar leitura:', error);
                showReaderMessage('Não foi possível parar a câmera. Atualize a página.');
            } finally {
                cameraOperationInProgress = false;
                cameraToggle.disabled = false;
            }
        };
        // ====================================================
        // INICIAR LEITURA
        // ====================================================
        const startReading = async () => {
            if (cameraOperationInProgress || isScanning) return;
            if (etapaAtual === 'concluido') {
                showWorkflowMessage('Identificação já concluída. Confira os dados e confirme a retirada.');
                return;
            }
            if (!isSecureCameraContext()) {
                showReaderMessage('A câmera exige conexão segura (HTTPS). Use a busca manual abaixo.');
                return;
            }
            cameraOperationInProgress = true;
            cameraToggle.disabled = true;
            try {
                await loadCameras();
                localStorage.setItem(CAMERA_STORAGE_KEY, cameraSelect.value);
                if (!scanner) {
                    scanner = new Html5Qrcode(reader.id);
                }
                await scanner.start(
                    cameraSelect.value,
                    {
                        fps: 10,
                        qrbox: (width, height) => {
                            const size = Math.min(Math.floor(Math.min(width, height) * 0.75), 240);
                            return { width: size, height: size };
                        }
                    },
                    handleScanSuccess,
                    () => { }
                );
                isScanning = true;
                cameraToggle.textContent = 'Parar leitura';
                cameraToggle.classList.add('is-scanning');
                cameraToggle.style.backgroundColor = '#dc2626';
                cameraToggle.style.borderColor = '#dc2626';
                showReaderMessage('');
                showWorkflowMessage('');
            } catch (error) {
                console.error('Erro ao iniciar leitura:', error);
                showReaderMessage(
                    error.message || 'Não foi possível acessar a câmera. Verifique a permissão do navegador.'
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
        cameraSelect.addEventListener('change', async () => {
            localStorage.setItem(CAMERA_STORAGE_KEY, cameraSelect.value);
            if (!isScanning) return;
            await stopReading();
            await startReading();
        });
        // ====================================================
        // LEITOR DIRETO NO FORMULÁRIO DE RETIRADA
        // ====================================================

        const readerColaboradorEl = document.getElementById('reader-colaborador');
        const retiradaFeedback = document.getElementById('retirada-feedback');
        const setorInput = document.getElementById('setor');
        let scannerColaborador = null;

        const showRetiradaFeedback = (msg) => {
            if (retiradaFeedback) {
                retiradaFeedback.textContent = msg;
                retiradaFeedback.hidden = !msg;
            }
            showWorkflowMessage(msg);
        };

        if (iniciarLeituraColaborador && readerColaboradorEl) {
            iniciarLeituraColaborador.addEventListener('click', async () => {
                if (scannerColaborador) {
                    await scannerColaborador.stop().catch(() => { });
                    await scannerColaborador.clear().catch(() => { });
                    scannerColaborador = null;
                    readerColaboradorEl.hidden = true;
                    iniciarLeituraColaborador.textContent = '📷 Ler QR Code do colaborador';
                    return;
                }

                if (isScanning) {
                    await stopReading();
                }

                try {
                    await loadCameras();
                    readerColaboradorEl.hidden = false;
                    iniciarLeituraColaborador.textContent = '⏹ Fechar câmera';
                    showRetiradaFeedback('');

                    scannerColaborador = new Html5Qrcode('reader-colaborador');
                    await scannerColaborador.start(
                        cameraSelect.value,
                        { fps: 10, qrbox: { width: 200, height: 200 } },
                        async (decodedText) => {
                            try {
                                const ok = await identificarColaborador(decodedText);
                                if (ok) {
                                    await scannerColaborador.stop().catch(() => { });
                                    await scannerColaborador.clear().catch(() => { });
                                    scannerColaborador = null;
                                    readerColaboradorEl.hidden = true;
                                    iniciarLeituraColaborador.hidden = true;

                                    ferramentaIdentificada = true;
                                    etapaAtual = 'concluido';
                                    atualizarEtapasVisuais();

                                    if (confirmarRetirada) {
                                        confirmarRetirada.disabled = false;
                                    }

                                    showRetiradaFeedback('');

                                    // Foca automaticamente no campo Setor de destino
                                    if (setorInput) {
                                        setorInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
                                        setorInput.focus();
                                    }
                                }
                            } catch (err) {
                                showRetiradaFeedback(err.message || 'QR Code do colaborador inválido.');
                            }
                        },
                        () => { }
                    );
                } catch (err) {
                    readerColaboradorEl.hidden = true;
                    iniciarLeituraColaborador.textContent = '📷 Ler QR Code do colaborador';
                    showRetiradaFeedback(err.message || 'Não foi possível abrir a câmera.');
                }
            });
        }

        // ====================================================
        // ESTADO INICIAL DA PÁGINA
        // ====================================================

        atualizarEtapasVisuais();

        if (!isSecureCameraContext()) {
            showReaderMessage('A câmera exige conexão segura (HTTPS). Use a busca manual abaixo.');
        }

        if (identificacaoConcluida) {
            etapaAtual = 'concluido';
            colaboradorIdentificado = true;
            ferramentaIdentificada = true;
            atualizarEtapasVisuais();
            cameraToggle.disabled = true;
            cameraToggle.textContent = 'Identificação concluída';
            if (confirmarRetirada) confirmarRetirada.disabled = false;
            showWorkflowMessage('✓ Identificação concluída. Informe o setor e confirme a retirada.');
        } else if (colaboradorIdentificado) {
            etapaAtual = 'ferramenta';
            atualizarEtapasVisuais();
            if (confirmarRetirada) confirmarRetirada.disabled = false;
            showWorkflowMessage('✓ Colaborador identificado.');
        } else {
            showWorkflowMessage('');
        }

        // ====================================================
        // CONFIRMAR RETIRADA
        // ====================================================

        if (retiradaForm) {
            retiradaForm.addEventListener('submit', async (event) => {
                if (!colaboradorIdentificado || !identificadorAtual) {
                    event.preventDefault();
                    showRetiradaFeedback('Leia o QR Code do colaborador antes de confirmar a retirada.');
                    return;
                }

                identificadorInput.value = identificadorAtual;

                if (scannerColaborador) {
                    await scannerColaborador.stop().catch(() => { });
                    await scannerColaborador.clear().catch(() => { });
                    scannerColaborador = null;
                }

                if (isScanning) {
                    await stopReading();
                }
            });
        }

        // ========================================================
        // FILTROS DO INVENTÁRIO
        // ========================================================
        const filterForm = document.querySelector('[data-filter-form]');
        if (filterForm) {
            const searchInput = filterForm.querySelector('[data-filter-search]');
            const categorySelect = filterForm.querySelector('[data-filter-category]');
            let searchTimeout;
            const submitFilters = () => {
                window.clearTimeout(searchTimeout);
                filterForm.requestSubmit();
            };
            if (searchInput) {
                searchInput.addEventListener('input', () => {
                    window.clearTimeout(searchTimeout);
                    searchTimeout = window.setTimeout(submitFilters, 350);
                });
            }
            if (categorySelect) {
                categorySelect.addEventListener('change', submitFilters);
            }
        }
    }) ();