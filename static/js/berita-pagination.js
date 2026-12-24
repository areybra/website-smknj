(function () {
    'use strict';

    const container = document.querySelector('[data-berita-results]');
    if (!container) return;

    const statusRegion = document.getElementById('berita-pagination-status');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let activeController = null;
    let requestSequence = 0;

    function setLoading(loading) {
        container.style.opacity = loading ? '0.6' : '';
        if (loading) {
            container.setAttribute('aria-busy', 'true');
        } else {
            container.removeAttribute('aria-busy');
        }
    }

    function announceUpdate() {
        if (!statusRegion) return;
        const info = container.querySelector('[data-berita-page-info]');
        statusRegion.textContent = info ? info.textContent.trim() : 'Daftar berita diperbarui.';
    }

    function revealResults() {
        if (typeof container.focus === 'function') {
            container.focus({ preventScroll: true });
        }
        container.scrollIntoView({
            behavior: reducedMotion.matches ? 'auto' : 'smooth',
            block: 'start',
        });
    }

    async function loadPage(url, options) {
        const settings = Object.assign({ pushHistory: true, reveal: true }, options);
        const requestId = ++requestSequence;

        if (activeController) activeController.abort();
        const controller = new AbortController();
        activeController = controller;
        setLoading(true);

        try {
            const response = await fetch(url, {
                headers: { 'X-Requested-With': 'fetch' },
                credentials: 'same-origin',
                signal: controller.signal,
            });
            if (!response.ok) throw new Error('HTTP ' + response.status);

            const html = await response.text();
            if (requestId !== requestSequence) return;

            container.innerHTML = html;

            if (settings.pushHistory && window.history.pushState) {
                window.history.pushState({ beritaPage: true }, '', url);
            }

            announceUpdate();
            if (settings.reveal) revealResults();
        } catch (error) {
            if (error.name === 'AbortError' || requestId !== requestSequence) return;
            window.location.assign(url);
        } finally {
            if (requestId === requestSequence) {
                activeController = null;
                setLoading(false);
            }
        }
    }

    container.addEventListener('click', function (event) {
        if (event.defaultPrevented || event.button !== 0) return;
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

        const link = event.target.closest('a[href]');
        if (!link || !container.contains(link)) return;
        if (!link.closest('[data-berita-pagination]')) return;
        if (link.target && link.target !== '_self') return;

        event.preventDefault();
        loadPage(link.href, { pushHistory: true, reveal: true });
    });

    window.addEventListener('popstate', function () {
        loadPage(window.location.href, { pushHistory: false, reveal: false });
    });
})();
