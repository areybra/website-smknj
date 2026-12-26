(function () {
    'use strict';

    const root = document.querySelector('[data-radja-chat]');
    if (!root) return;

    const panel = root.querySelector('[data-radja-panel]');
    const launcher = root.querySelector('[data-radja-launcher]');
    const closeButton = root.querySelector('[data-radja-close]');
    const clearButton = root.querySelector('[data-radja-clear]');
    const messages = root.querySelector('[data-radja-messages]');
    const welcomeNode = messages.querySelector('[data-radja-welcome]');
    const suggestions = root.querySelector('[data-radja-suggestions]');
    const form = root.querySelector('[data-radja-form]');
    const input = root.querySelector('[data-radja-input]');
    const sendButton = root.querySelector('[data-radja-send]');
    const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');

    const endpoint = root.dataset.radjaEndpoint;
    const maxLength = parseInt(root.dataset.radjaMaxLength, 10) || 500;
    const csrfToken = csrfInput ? csrfInput.value : '';
    const STORAGE_KEY = 'smknj.radja.history.v1';
    const MAX_STORED_MESSAGES = 12;
    const MAX_STORED_TEXT = 1200;
    const GENERIC_ERROR = 'Maaf, Radja sedang tidak dapat menjawab. Silakan coba lagi beberapa saat lagi atau hubungi sekolah melalui halaman Kontak.';
    const RATE_LIMIT_ERROR = 'Terlalu banyak pertanyaan dalam waktu singkat. Silakan tunggu beberapa menit lalu coba lagi.';

    let stored = loadHistory();
    let loading = false;
    let activeController = null;
    let requestSequence = 0;

    function loadHistory() {
        try {
            const raw = window.sessionStorage.getItem(STORAGE_KEY);
            if (!raw) return [];
            const parsed = JSON.parse(raw);
            if (!Array.isArray(parsed)) return [];
            return parsed
                .filter(function (item) {
                    return (
                        item &&
                        (item.role === 'user' || item.role === 'model') &&
                        typeof item.text === 'string' &&
                        item.text.trim()
                    );
                })
                .slice(-MAX_STORED_MESSAGES)
                .map(function (item) {
                    return {
                        role: item.role,
                        text: item.text.trim().slice(0, MAX_STORED_TEXT),
                    };
                });
        } catch (error) {
            return [];
        }
    }

    function saveHistory() {
        try {
            window.sessionStorage.setItem(
                STORAGE_KEY,
                JSON.stringify(stored.slice(-MAX_STORED_MESSAGES))
            );
        } catch (error) {
            // sessionStorage dapat dinonaktifkan di mode privat; chat tetap berjalan.
        }
    }

    function scrollToBottom() {
        window.requestAnimationFrame(function () {
            messages.scrollTop = messages.scrollHeight;
        });
    }

    function appendMessage(role, text, extraClass) {
        const bubble = document.createElement('p');
        bubble.className =
            'radja-message ' +
            (role === 'user' ? 'radja-message--user' : 'radja-message--bot');
        if (extraClass) bubble.classList.add(extraClass);
        bubble.textContent = text;
        messages.appendChild(bubble);
        scrollToBottom();
        return bubble;
    }

    function showTyping() {
        const bubble = document.createElement('div');
        bubble.className = 'radja-message radja-message--bot radja-typing';
        bubble.setAttribute('data-radja-typing', '');

        const dots = document.createElement('span');
        dots.className = 'radja-typing-dots';
        dots.setAttribute('aria-hidden', 'true');
        for (let index = 0; index < 3; index += 1) {
            const dot = document.createElement('span');
            dot.className = 'radja-typing-dot';
            dots.appendChild(dot);
        }

        const label = document.createElement('span');
        label.className = 'radja-visually-hidden';
        label.textContent = 'Radja sedang mengetik';

        bubble.appendChild(dots);
        bubble.appendChild(label);
        messages.appendChild(bubble);
        scrollToBottom();
        return bubble;
    }

    function updateSendState() {
        sendButton.disabled = loading || !input.value.trim();
    }

    function setLoading(isLoading) {
        loading = isLoading;
        input.disabled = isLoading;
        if (isLoading) {
            panel.setAttribute('aria-busy', 'true');
        } else {
            panel.removeAttribute('aria-busy');
        }
        updateSendState();
    }

    function resizeInput() {
        input.style.height = 'auto';
        const nextHeight = Math.min(input.scrollHeight, 104);
        input.style.height = nextHeight + 'px';
    }

    function openPanel() {
        panel.hidden = false;
        launcher.setAttribute('aria-expanded', 'true');
        scrollToBottom();
        window.requestAnimationFrame(function () {
            input.focus({ preventScroll: true });
        });
    }

    function closePanel() {
        panel.hidden = true;
        launcher.setAttribute('aria-expanded', 'false');
        launcher.focus({ preventScroll: true });
    }

    function togglePanel() {
        if (panel.hidden) {
            openPanel();
        } else {
            closePanel();
        }
    }

    function resetInput() {
        input.value = '';
        resizeInput();
        updateSendState();
    }

    function clearConversation() {
        requestSequence += 1;
        if (activeController) {
            activeController.abort();
            activeController = null;
        }
        stored = [];
        saveHistory();
        Array.prototype.slice.call(messages.children).forEach(function (node) {
            if (node !== welcomeNode) node.remove();
        });
        setLoading(false);
        resetInput();
        scrollToBottom();
        input.focus({ preventScroll: true });
    }

    async function sendMessage(rawText) {
        const message = (rawText || '').trim();
        if (!message || loading) return;
        if (message.length > maxLength) {
            appendMessage(
                'model',
                'Pesan terlalu panjang. Mohon ringkas pertanyaan maksimal ' +
                    maxLength +
                    ' karakter.',
                'radja-message--error'
            );
            return;
        }

        const history = stored.slice(-MAX_STORED_MESSAGES);
        appendMessage('user', message);
        resetInput();
        setLoading(true);

        const typing = showTyping();
        const sequence = ++requestSequence;
        const controller = new AbortController();
        activeController = controller;

        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    Accept: 'application/json',
                    'X-CSRFToken': csrfToken,
                },
                body: JSON.stringify({ message: message, history: history }),
                signal: controller.signal,
            });

            let payload = null;
            try {
                payload = await response.json();
            } catch (error) {
                payload = null;
            }

            if (sequence !== requestSequence) return;

            if (!response.ok) {
                let errorMessage = GENERIC_ERROR;
                if (response.status === 429) {
                    errorMessage = RATE_LIMIT_ERROR;
                } else if (response.status === 403) {
                    errorMessage =
                        'Sesi halaman sudah berakhir. Muat ulang halaman lalu coba lagi.';
                } else if (payload && typeof payload.error === 'string' && payload.error) {
                    errorMessage = payload.error;
                }
                appendMessage('model', errorMessage, 'radja-message--error');
                return;
            }

            const reply =
                payload && typeof payload.reply === 'string' ? payload.reply.trim() : '';
            if (!reply) {
                appendMessage('model', GENERIC_ERROR, 'radja-message--error');
                return;
            }

            appendMessage('model', reply);
            stored = stored
                .concat([
                    { role: 'user', text: message },
                    { role: 'model', text: reply.slice(0, MAX_STORED_TEXT) },
                ])
                .slice(-MAX_STORED_MESSAGES);
            saveHistory();
        } catch (error) {
            if (error && error.name === 'AbortError') return;
            if (sequence !== requestSequence) return;
            appendMessage('model', GENERIC_ERROR, 'radja-message--error');
        } finally {
            if (sequence === requestSequence) {
                if (typing && typing.parentNode) typing.remove();
                activeController = null;
                setLoading(false);
                if (!panel.hidden) {
                    input.focus({ preventScroll: true });
                }
            }
        }
    }

    stored.forEach(function (item) {
        appendMessage(item.role, item.text);
    });
    if (stored.length) scrollToBottom();

    launcher.addEventListener('click', togglePanel);
    closeButton.addEventListener('click', closePanel);
    clearButton.addEventListener('click', clearConversation);

    panel.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') {
            event.preventDefault();
            closePanel();
        }
    });

    suggestions.addEventListener('click', function (event) {
        const chip = event.target.closest('[data-radja-suggestion]');
        if (!chip) return;
        sendMessage(chip.getAttribute('data-radja-suggestion') || chip.textContent);
    });

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        sendMessage(input.value);
    });

    input.addEventListener('input', function () {
        resizeInput();
        updateSendState();
    });

    input.addEventListener('keydown', function (event) {
        if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
            event.preventDefault();
            if (!loading) form.requestSubmit();
        }
    });

    setLoading(false);
    resizeInput();
})();
