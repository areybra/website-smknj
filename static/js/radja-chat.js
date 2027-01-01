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
    const consentInput = root.querySelector('[data-radja-consent]');
    const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');

    const endpoint = root.dataset.radjaEndpoint;
    const maxLength = parseInt(root.dataset.radjaMaxLength, 10) || 500;
    const csrfToken = csrfInput ? csrfInput.value : '';
    const STORAGE_KEY = 'smknj.radja.history.v1';
    const CONSENT_STORAGE_KEY = 'smknj.radja.consent.v1';
    const MAX_STORED_MESSAGES = 12;
    const MAX_STORED_TEXT = 1200;
    const GENERIC_ERROR = 'Maaf, Radja sedang tidak dapat menjawab. Silakan coba lagi beberapa saat lagi atau hubungi sekolah melalui halaman Kontak.';
    const RATE_LIMIT_ERROR = 'Terlalu banyak pertanyaan dalam waktu singkat. Silakan tunggu beberapa menit lalu coba lagi.';

    let stored = loadHistory();
    let loading = false;
    let activeController = null;
    let requestSequence = 0;

    function loadConsent() {
        if (!consentInput) return false;
        try {
            return window.localStorage.getItem(CONSENT_STORAGE_KEY) === '1';
        } catch (error) {
            return false;
        }
    }

    function saveConsent(allowed) {
        try {
            window.localStorage.setItem(CONSENT_STORAGE_KEY, allowed ? '1' : '0');
        } catch (error) {
            // localStorage dapat dinonaktifkan di mode privat; izin tetap dipakai di sesi ini.
        }
    }

    function isConsentGiven() {
        return Boolean(consentInput && consentInput.checked);
    }

    if (consentInput) {
        consentInput.checked = loadConsent();
        consentInput.addEventListener('change', function () {
            saveConsent(consentInput.checked);
        });
    }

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

    function sanitizeLink(rawUrl) {
        let value = String(rawUrl || '').trim();
        if (!value) return null;
        if (value.charAt(0) === '<' && value.charAt(value.length - 1) === '>') {
            value = value.slice(1, -1).trim();
        }
        value = value.split(/\s+/)[0];
        if (!value || /[\u0000-\u001f\u007f\\]/.test(value)) return null;

        try {
            if (value.charAt(0) === '/') {
                if (value.indexOf('//') === 0) return null;
                const parsed = new URL(value, window.location.origin);
                if (parsed.origin !== window.location.origin) return null;
                const anchor = document.createElement('a');
                anchor.href = parsed.pathname + parsed.search + parsed.hash;
                anchor.className = 'radja-link';
                return anchor;
            }
            if (/^https?:\/\//i.test(value)) {
                const parsed = new URL(value);
                if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
                    return null;
                }
                const anchor = document.createElement('a');
                anchor.href = parsed.href;
                anchor.className = 'radja-link radja-link--external';
                anchor.target = '_blank';
                anchor.rel = 'noopener noreferrer';
                return anchor;
            }
        } catch (error) {
            return null;
        }
        return null;
    }

    function appendInline(parent, text, depth) {
        const level = depth || 0;
        if (level > 6) {
            parent.appendChild(document.createTextNode(text));
            return;
        }

        let buffer = '';
        let index = 0;

        function flush() {
            if (!buffer) return;
            parent.appendChild(document.createTextNode(buffer));
            buffer = '';
        }

        while (index < text.length) {
            const char = text.charAt(index);

            if (
                char === '\\' &&
                index + 1 < text.length &&
                /[\\`*_{}\[\]()#+\-.!~]/.test(text.charAt(index + 1))
            ) {
                buffer += text.charAt(index + 1);
                index += 2;
                continue;
            }

            if (char === '`') {
                const end = text.indexOf('`', index + 1);
                if (end > index + 1) {
                    flush();
                    const code = document.createElement('code');
                    code.textContent = text.slice(index + 1, end);
                    parent.appendChild(code);
                    index = end + 1;
                    continue;
                }
            }

            if (text.slice(index, index + 2) === '**') {
                const end = text.indexOf('**', index + 2);
                if (end > index + 2 && text.slice(index + 2, end).trim()) {
                    flush();
                    const strong = document.createElement('strong');
                    appendInline(strong, text.slice(index + 2, end), level + 1);
                    parent.appendChild(strong);
                    index = end + 2;
                    continue;
                }
            }

            if (text.slice(index, index + 2) === '~~') {
                const end = text.indexOf('~~', index + 2);
                if (end > index + 2) {
                    flush();
                    const strike = document.createElement('del');
                    appendInline(strike, text.slice(index + 2, end), level + 1);
                    parent.appendChild(strike);
                    index = end + 2;
                    continue;
                }
            }

            if (
                char === '*' &&
                text.charAt(index + 1) !== '*' &&
                index + 1 < text.length &&
                !/\s/.test(text.charAt(index + 1))
            ) {
                let end = index + 1;
                while (end < text.length) {
                    end = text.indexOf('*', end);
                    if (end === -1) break;
                    if (text.charAt(end - 1) !== '*' && text.charAt(end + 1) !== '*') break;
                    end += 1;
                }
                if (end > index + 1 && !/\s/.test(text.charAt(end - 1))) {
                    flush();
                    const em = document.createElement('em');
                    appendInline(em, text.slice(index + 1, end), level + 1);
                    parent.appendChild(em);
                    index = end + 1;
                    continue;
                }
            }

            if (char === '[') {
                const labelEnd = text.indexOf('](', index + 1);
                if (labelEnd !== -1) {
                    const urlEnd = text.indexOf(')', labelEnd + 2);
                    if (urlEnd !== -1) {
                        const label = text.slice(index + 1, labelEnd).trim();
                        const anchor = label
                            ? sanitizeLink(text.slice(labelEnd + 2, urlEnd))
                            : null;
                        if (anchor) {
                            flush();
                            appendInline(anchor, label, level + 1);
                            parent.appendChild(anchor);
                            index = urlEnd + 1;
                            continue;
                        }
                    }
                }
            }

            if (
                char === '/' &&
                (index === 0 || !/[A-Za-z0-9_\/]/.test(text.charAt(index - 1)))
            ) {
                const match = text
                    .slice(index)
                    .match(
                        /^\/(?:program-studi|ektrakurikuler|pengumuman|berita|profil-sekolah|struktur-sekolah|fasilitas|jadwal-kelas|kontak)(?:\/[A-Za-z0-9_-]+)*\/?/
                    );
                if (match) {
                    const anchor = sanitizeLink(match[0]);
                    if (anchor) {
                        flush();
                        anchor.textContent = match[0];
                        parent.appendChild(anchor);
                        index += match[0].length;
                        continue;
                    }
                }
            }

            if (
                (text.slice(index, index + 8) === 'https://' ||
                    text.slice(index, index + 7) === 'http://') &&
                (index === 0 || /[\s(\[]/.test(text.charAt(index - 1)))
            ) {
                let end = index;
                while (end < text.length && !/[\s<>]/.test(text.charAt(end))) {
                    end += 1;
                }
                let urlText = text.slice(index, end);
                let trailing = '';
                while (/[.,;:!?]$/.test(urlText)) {
                    trailing = urlText.slice(-1) + trailing;
                    urlText = urlText.slice(0, -1);
                }
                const anchor =
                    urlText.indexOf('://') > 0 ? sanitizeLink(urlText) : null;
                if (anchor) {
                    flush();
                    anchor.textContent = urlText;
                    parent.appendChild(anchor);
                    buffer += trailing;
                    index = end;
                    continue;
                }
            }

            buffer += char;
            index += 1;
        }

        flush();
    }

    function renderRichText(value) {
        const fragment = document.createDocumentFragment();
        const lines = String(value || '')
            .replace(/\r\n?/g, '\n')
            .split('\n');
        let index = 0;

        while (index < lines.length) {
            const line = lines[index];
            if (!line.trim()) {
                index += 1;
                continue;
            }

            if (/^\s*[-*•]\s+/.test(line)) {
                const list = document.createElement('ul');
                while (index < lines.length) {
                    const match = lines[index].match(/^\s*[-*•]\s+(.*)$/);
                    if (!match) break;
                    const item = document.createElement('li');
                    appendInline(item, match[1]);
                    list.appendChild(item);
                    index += 1;
                }
                fragment.appendChild(list);
                continue;
            }

            if (/^\s*\d+[.)]\s+/.test(line)) {
                const list = document.createElement('ol');
                while (index < lines.length) {
                    const match = lines[index].match(/^\s*\d+[.)]\s+(.*)$/);
                    if (!match) break;
                    const item = document.createElement('li');
                    appendInline(item, match[1]);
                    list.appendChild(item);
                    index += 1;
                }
                fragment.appendChild(list);
                continue;
            }

            const boldHeading = line.match(/^\s*\*\*([^*]+?)\*\*\s*$/);
            if (boldHeading) {
                const title = document.createElement('p');
                title.className = 'radja-rich-heading';
                appendInline(title, boldHeading[1]);
                fragment.appendChild(title);
                index += 1;
                continue;
            }

            const heading = line.match(/^\s*#{1,6}\s+(.*)$/);
            if (heading) {
                const title = document.createElement('p');
                title.className = 'radja-rich-heading';
                appendInline(title, heading[1].replace(/\s+#+\s*$/, ''));
                fragment.appendChild(title);
                index += 1;
                continue;
            }

            const paragraphLines = [line];
            index += 1;
            while (
                index < lines.length &&
                lines[index].trim() &&
                !/^\s*(?:[-*•]|\d+[.)])\s+/.test(lines[index]) &&
                !/^\s*#{1,6}\s+/.test(lines[index]) &&
                !/^\s*\*\*([^*]+?)\*\*\s*$/.test(lines[index])
            ) {
                paragraphLines.push(lines[index]);
                index += 1;
            }
            const paragraph = document.createElement('p');
            paragraphLines.forEach(function (part, lineIndex) {
                if (lineIndex > 0) paragraph.appendChild(document.createElement('br'));
                appendInline(paragraph, part);
            });
            fragment.appendChild(paragraph);
        }

        return fragment;
    }

    function appendMessage(role, text, extraClass) {
        const isRich = role === 'model' && !extraClass;
        const bubble = document.createElement(isRich ? 'div' : 'p');
        bubble.className =
            'radja-message ' +
            (role === 'user' ? 'radja-message--user' : 'radja-message--bot');
        if (extraClass) bubble.classList.add(extraClass);
        if (isRich) {
            bubble.classList.add('radja-message--rich');
            bubble.appendChild(renderRichText(text));
        } else {
            bubble.textContent = text;
        }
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

    let resizeFrame = 0;

    function resizeInput() {
        if (panel.hidden) return;
        input.style.height = 'auto';
        const nextHeight = Math.min(input.scrollHeight, 80);
        input.style.height = nextHeight + 'px';
    }

    function scheduleResizeInput() {
        if (resizeFrame) return;
        resizeFrame = window.requestAnimationFrame(function () {
            resizeFrame = 0;
            resizeInput();
        });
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
                body: JSON.stringify({
                    message: message,
                    history: history,
                    consent: isConsentGiven(),
                }),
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
        scheduleResizeInput();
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
