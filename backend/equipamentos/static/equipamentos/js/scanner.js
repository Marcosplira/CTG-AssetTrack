(() => {
    const reader = document.getElementById('reader');

    if (reader) {
        window.addEventListener('load', () => {
            if (typeof Html5QrcodeScanner === 'undefined') {
                reader.textContent = 'Leitor indisponível. Use a busca manual pelo código.';
                return;
            }

            const onScanSuccess = (decodedText) => {
                const match = decodedText.match(/\bID:\s*([^|]+)/i);
                const codigo = match ? match[1].trim() : decodedText.trim();
                const url = new URL(window.location.href);
                url.search = new URLSearchParams({ codigo }).toString();
                window.location.assign(url);
            };

            new Html5QrcodeScanner('reader', { fps: 10, qrbox: 230 }).render(onScanSuccess);
        }, { once: true });
    }

    const quickFilterGroup = document.querySelector('[data-quick-filters]');
    if (quickFilterGroup) {
        const filterButtons = Array.from(quickFilterGroup.querySelectorAll('[data-quick-filter]'));
        const assetRows = Array.from(document.querySelectorAll('[data-asset-row]'));
        const emptyRow = document.querySelector('[data-quick-filter-empty]');
        const summary = document.querySelector('[data-quick-filter-summary]');
        const totalResults = summary ? Number(summary.dataset.totalResults) : assetRows.length;

        const applyQuickFilter = (status) => {
            let visibleCount = 0;

            assetRows.forEach((row) => {
                const visible = status === 'TODOS' || row.dataset.situacao === status;
                row.hidden = !visible;
                if (visible) visibleCount += 1;
            });

            filterButtons.forEach((button) => {
                button.setAttribute('aria-pressed', String(button.dataset.quickFilter === status));
            });

            if (emptyRow) emptyRow.hidden = visibleCount > 0;
            if (summary) {
                summary.textContent = `Exibindo ${visibleCount} de ${assetRows.length} ativos nesta página; ${totalResults} no resultado atual.`;
            }
        };

        filterButtons.forEach((button) => {
            const status = button.dataset.quickFilter;
            const count = assetRows.filter((row) => status === 'TODOS' || row.dataset.situacao === status).length;
            const countElement = button.querySelector('[data-filter-count]');
            if (countElement) countElement.textContent = String(count);

            button.addEventListener('click', () => applyQuickFilter(status));
        });

        const selectedButton = filterButtons.find((button) => button.getAttribute('aria-pressed') === 'true')
            || filterButtons[0];
        if (selectedButton) applyQuickFilter(selectedButton.dataset.quickFilter);
    }

    const printLabelButton = document.querySelector('[data-print-label]');
    if (printLabelButton) {
        printLabelButton.addEventListener('click', () => window.print());
    }
})();
