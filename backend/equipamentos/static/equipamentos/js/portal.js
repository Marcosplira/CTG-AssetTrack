(() => {
    const button = document.querySelector('[data-scroll-top]');
    if (!button) return;

    const updateVisibility = () => {
        button.hidden = window.scrollY < 280;
    };

    window.addEventListener('scroll', updateVisibility, { passive: true });
    button.addEventListener('click', () => {
        const behavior = window.matchMedia('(prefers-reduced-motion: reduce)').matches
            ? 'auto'
            : 'smooth';
        window.scrollTo({ top: 0, behavior });
    });
    updateVisibility();
})();
