(() => {
    const reader = document.getElementById('reader');
    const cameraSelect = document.getElementById('camera-select');
    const cameraToggle = document.getElementById('camera-toggle');
    const readerMessage = document.getElementById('reader-message');

    if (reader && cameraSelect && cameraToggle && readerMessage) {
        let scanner = null;
        let cameras = [];
        let isScanning = false;
        let cameraOperationInProgress = false;

        const showReaderMessage = (message) => {
            readerMessage.textContent = message;
            readerMessage.hidden = !message;
        };

        const isSecureCameraContext = () => (
            window.isSecureContext
            || ['localhost', '127.0.0.1', '::1'].includes(window.location.hostname)
        );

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

            cameraSelect.replaceChildren();
            cameras.forEach((camera, index) => {
                const option = document.createElement('option');
                option.value = camera.id;
                option.textContent = camera.label || `Câmera ${index + 1}`;
                cameraSelect.append(option);
            });
            cameraSelect.disabled = false;
        };

        const handleScanSuccess = (decodedText) => {
            const match = decodedText.match(/\bID:\s*([^|]+)/i);
            const codigo = match ? match[1].trim() : decodedText.trim();
            const url = new URL(window.location.href);
            url.search = new URLSearchParams({ codigo }).toString();
            window.location.assign(url);
        };

        const stopReading = async () => {
            if (!scanner || !isScanning) return;

            cameraOperationInProgress = true;
            cameraToggle.disabled = true;
            try {
                await scanner.stop();
                await scanner.clear();
                isScanning = false;
                cameraToggle.textContent = 'Iniciar leitura';
                showReaderMessage('');
            } catch (error) {
                console.error('Não foi possível encerrar a leitura do QR Code:', error);
                showReaderMessage('Não foi possível parar a câmera. Atualize a página e tente novamente.');
            } finally {
                cameraOperationInProgress = false;
                cameraToggle.disabled = false;
            }
        };

        const startReading = async () => {
            if (cameraOperationInProgress) return;
            if (!isSecureCameraContext()) {
                showReaderMessage('A câmera exige conexão segura (HTTPS). Você ainda pode buscar pelo código manualmente.');
                return;
            }

            cameraOperationInProgress = true;
            cameraToggle.disabled = true;
            try {
                await loadCameras();
                if (!scanner) scanner = new Html5Qrcode(reader.id);

                await scanner.start(
                    cameraSelect.value,
                    {
                        fps: 10,
                        qrbox: (width, height) => {
                            const size = Math.min(Math.floor(Math.min(width, height) * 0.8), 260);
                            return { width: size, height: size };
                        },
                    },
                    handleScanSuccess,
                    () => {},
                );
                isScanning = true;
                cameraToggle.textContent = 'Parar leitura';
                showReaderMessage('');
            } catch (error) {
                console.error('Não foi possível iniciar a leitura do QR Code:', error);
                showReaderMessage('Não foi possível acessar a câmera. Verifique a permissão do navegador e tente novamente.');
            } finally {
                cameraOperationInProgress = false;
                cameraToggle.disabled = false;
            }
        };

        cameraToggle.addEventListener('click', () => {
            if (isScanning) {
                stopReading();
            } else {
                startReading();
            }
        });

        cameraSelect.addEventListener('change', async () => {
            if (!isScanning) return;
            await stopReading();
            await startReading();
        });

        if (!isSecureCameraContext()) {
            showReaderMessage('A câmera exige conexão segura (HTTPS). Você ainda pode buscar pelo código manualmente.');
        }
    }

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
    
})();

