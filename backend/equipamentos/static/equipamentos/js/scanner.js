(() => {
    const reader = document.getElementById('reader');
    if (!reader) return;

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
})();
