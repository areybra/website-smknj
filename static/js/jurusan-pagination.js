(function () {
    'use strict';

    const container = document.querySelector('[data-jurusan-pagination]');
    if (!container) return;

    const statusRegion = document.getElementById('jurusan-status');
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
        const info = container.querySelector('[data-jurusan-page-info]');
        if (info) {
            statusRegion.textContent = info.textContent.trim().replace('Halaman', 'Menampilkan halaman');
        } else {
            statusRegion.textContent = 'Daftar jurusan diperbarui.';
        }
    }

    function cleanUrlFor(url) {
        const parsed = new URL(url, window.location.href);
        return parsed.pathname + parsed.search;
    }

    async function loadPage(url, options) {
        const settings = Object.assign({ pushHistory: true, focus: true }, options);
        const requestId = ++requestSequence;
        const cleanUrl = cleanUrlFor(url);

        if (activeController) activeController.abort();
        const controller = new AbortController();
        activeController = controller;
        setLoading(true);

        try {
            const response = await fetch(cleanUrl, {
                headers: { 'X-Requested-With': 'fetch' },
                credentials: 'same-origin',
                signal: controller.signal,
            });
            if (!response.ok) throw new Error('HTTP ' + response.status);

            const html = await response.text();
            if (requestId !== requestSequence) return;

            container.innerHTML = html;

            if (settings.pushHistory && window.history.pushState) {
                window.history.pushState({ jurusanPage: true }, '', cleanUrl);
            }

            announceUpdate();
            if (settings.focus) {
                container.focus({ preventScroll: true });
            }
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

        const link = event.target.closest('a[data-jurusan-page-link]');
        if (!link || !container.contains(link)) return;
        if (link.target && link.target !== '_self') return;

        event.preventDefault();
        loadPage(link.href, { pushHistory: true, focus: true });
    });

    window.addEventListener('popstate', function () {
        loadPage(window.location.href, { pushHistory: false, focus: false });
    });
})();
