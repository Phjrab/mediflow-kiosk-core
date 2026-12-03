(function () {
    'use strict';

    var allowedPaths = ['/', '/index', '/report', '/result', '/screening/summary'];
    var currentPath = (window.location.pathname || '').toLowerCase();
    var canRender = allowedPaths.some(function (p) {
        return currentPath === p || currentPath.indexOf(p + '/') === 0;
    });

    if (!canRender) {
        return;
    }

    if (document.getElementById('ai-chat-root')) {
        return;
    }

    // Shared variables
    var root, panel, messages, input, sendBtn, header, title, closeBtn, fab;
    var greetingRow = null;
    var apiKeyConfigured = false;

    function getTranslation(key) {
        // Try to get from i18n engine first
        if (typeof window.i18n !== 'undefined' && window.i18n.getTranslation) {
            var trans = window.i18n.getTranslation(key);
            if (trans) return trans;
        }
        
        // Fallback: try to get directly from translations object
        if (typeof window.translations !== 'undefined' && window.translations) {
            var lang = 'ko'; // default
            try {
                // Get language from localStorage (same way as i18n does)
                var saved = localStorage.getItem('i18n_language') || localStorage.getItem('selectedLanguage') || 'ko';
                lang = String(saved).slice(0, 2).toLowerCase();
            } catch (e) {}
            
            if (window.translations[lang] && window.translations[lang][key]) {
                return window.translations[lang][key];
            }
        }
        
        return '';
    }

    function scrollToBottom() {
        messages.scrollTop = messages.scrollHeight;
    }

    function appendMessage(role, text, opts) {
        var options = opts || {};
        var row = document.createElement('div');
        row.className = 'ai-chat-row ' + role;

        var bubble = document.createElement('div');
        bubble.className = 'ai-chat-bubble';

        if (options.typing) {
            var typing = document.createElement('span');
            typing.className = 'ai-chat-typing';
            typing.innerHTML = '<span class="ai-chat-dot"></span><span class="ai-chat-dot"></span><span class="ai-chat-dot"></span>';
            bubble.appendChild(typing);
        } else {
            bubble.textContent = text;
        }

        row.appendChild(bubble);
        messages.appendChild(row);
        scrollToBottom();

        return row;
    }

    function examReference() {
        const id = sessionStorage.getItem('screening_exam_id');
        // On the welcome screen a previous user's result must never be in scope.
        return id && currentPath !== '/' && currentPath !== '/index'
            ? {exam_id:id, version:Number(sessionStorage.getItem('screening_exam_version'))}
            : {exam_id:null, version:null};
    }

    async function checkApiKeyStatus() {
        try {
            var response = await fetch('/api/chat/status');
            var data = await response.json();
            apiKeyConfigured = response.ok && data.status === 'configured';
            return apiKeyConfigured;
        } catch (e) {
            apiKeyConfigured = false;
            return false;
        }
    }

    async function requestLlmReply(userText, ref) {
        var response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_message: userText,
                exam_id: ref.exam_id, version: ref.version
            })
        });

        var data = {};
        try {
            data = await response.json();
        } catch (e) {
            data = {};
        }

        if (!response.ok || data.status !== 'ok' || !data.reply) {
            var reasons = {
                busy: '다른 상담 답변을 작성 중입니다. 잠시 뒤 질문을 보내 주세요.',
                loading: '상담 모델이 준비 중입니다. 잠시 뒤 질문을 보내 주세요.',
                context_too_long: '질문과 대화가 길어졌습니다. 지금 궁금한 내용을 한 가지로 줄여 주세요.',
                output_truncated: '답변이 길어 완성되지 않았습니다. 질문을 한 가지로 좁혀 주세요.',
                request_timeout: '상담 모델의 응답 시간이 초과되었습니다.',
                connection_failed: '젯슨의 로컬 상담 모델에 연결할 수 없습니다.'
            };
            var message = reasons[data.error_code] || data.message;
            if (response.status === 409) message = '검사 정보가 변경되었습니다. 현재 검사 보고서를 다시 열어 주세요.';
            throw new Error(message || '상담 서버에서 응답을 받지 못했습니다.', {cause: 'chat-response'});
        }

        return String(data.reply).trim();
    }

    function setOpenState(open) {
        panel.hidden = !open;
        fab.setAttribute('aria-expanded', open ? 'true' : 'false');

        if (open) {
            closeBtn.focus({preventScroll: true});
            scrollToBottom();

            // Clear old messages and reinitialize with current language
            messages.innerHTML = '';
            
            // Add fresh greeting in current language
            var currentGreeting = getTranslation('chat_greeting') || '안녕하세요. AI 의료 상담입니다. 현재 불편한 증상이나 궁금한 점을 입력해 주세요.';
            greetingRow = appendMessage('ai', currentGreeting);
            
            // Check API key status when opening chat
            checkApiKeyStatus().then(function (hasKey) {
                if (!hasKey) {
                    var apiMsg = getTranslation('chat_api_unconfigured') || '선택한 설명 provider가 준비되지 않았습니다. 관리자에게 문의해 주세요.';
                    appendMessage('ai', apiMsg);
                    input.disabled = true;
                    sendBtn.disabled = true;
                } else {
                    input.disabled = false;
                    sendBtn.disabled = false;
                }
            });
        }
    }

    function sendMessage() {
        var text = (input.value || '').trim();
        if (!text || sendBtn.disabled) return;

        appendMessage('user', text);
        input.value = '';

        const ref = examReference();
        var typingRow = appendMessage('ai', '', { typing: true });
        sendBtn.disabled = true;

        window.setTimeout(async function () {
            try {
                var reply = await requestLlmReply(text, ref);
                if (!typingRow.isConnected || JSON.stringify(ref) !== JSON.stringify(examReference())) return;
                typingRow.remove();
                appendMessage('ai', reply);
            } catch (err) {
                if (!typingRow.isConnected || JSON.stringify(ref) !== JSON.stringify(examReference())) return;
                console.warn('[chat-widget] Chat service unavailable');
                typingRow.remove();
                appendMessage('ai', err.cause === 'chat-response' ? err.message : '키오스크 서버와 연결이 끊겼습니다. 연결 상태를 확인해 주세요.');
            } finally {
                sendBtn.disabled = false;
            }
        }, 700 + Math.floor(Math.random() * 500));
    }

    function maybeOffsetForFloatingThemeButton() {
        var floatingThemeBtn = document.querySelector('.theme-toggle-floating');
        if (!floatingThemeBtn) return;

        var styles = window.getComputedStyle(floatingThemeBtn);
        var isFixed = styles.position === 'fixed';
        var hasBottom = styles.bottom !== 'auto';
        var hasRight = styles.right !== 'auto';

        if (isFixed && hasBottom && hasRight) {
            root.classList.add('offset-for-theme');
        }
    }

    // Initialize DOM when document is ready
    function initializeChat() {
        root = document.createElement('div');
        root.id = 'ai-chat-root';
        root.className = 'ai-chat-root';

        panel = document.createElement('section');
        panel.className = 'ai-chat-panel';
        panel.hidden = true;
        panel.setAttribute('aria-label', 'AI 의료 상담 창');

        header = document.createElement('div');
        header.className = 'ai-chat-header';

        title = document.createElement('div');
        title.className = 'ai-chat-title';
        title.textContent = getTranslation('chat_title') || 'AI 의료 상담';

        closeBtn = document.createElement('button');
        closeBtn.className = 'ai-chat-close';
        closeBtn.type = 'button';
        closeBtn.setAttribute('aria-label', getTranslation('chat_close_btn') || '채팅 닫기');
        closeBtn.textContent = '×';

        header.appendChild(title);
        header.appendChild(closeBtn);

        messages = document.createElement('div');
        messages.className = 'ai-chat-messages';

        var inputWrap = document.createElement('div');
        inputWrap.className = 'ai-chat-input-wrap';

        input = document.createElement('input');
        input.className = 'ai-chat-input';
        input.type = 'text';
        if (!/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent)) {
            input.inputMode = 'none';
            input.setAttribute('virtualkeyboardpolicy', 'manual');
        }
        input.placeholder = getTranslation('chat_placeholder') || '증상이나 궁금한 점을 입력하세요.';
        input.setAttribute('maxlength', '300');

        sendBtn = document.createElement('button');
        sendBtn.className = 'ai-chat-send';
        sendBtn.type = 'button';
        sendBtn.textContent = 'Send';

        inputWrap.appendChild(input);
        inputWrap.appendChild(sendBtn);

        panel.appendChild(header);
        panel.appendChild(messages);
        panel.appendChild(inputWrap);

        fab = document.createElement('button');
        fab.className = 'ai-chat-fab';
        fab.type = 'button';
        fab.setAttribute('aria-label', 'AI 의료 상담 열기');
        fab.setAttribute('aria-expanded', 'false');
        fab.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3C6.48 3 2 6.94 2 11.8c0 2.8 1.52 5.28 3.89 6.9V22l3.17-1.73c.93.24 1.91.37 2.94.37 5.52 0 10-3.94 10-8.8S17.52 3 12 3zm0 15.2c-.93 0-1.81-.13-2.62-.36l-.75-.22-1.86 1.02.03-1.98-.63-.42C4.15 14.84 3.2 13.39 3.2 11.8c0-4.18 3.94-7.6 8.8-7.6s8.8 3.42 8.8 7.6-3.94 7.6-8.8 7.6z"></path></svg>';

        root.appendChild(panel);
        root.appendChild(fab);
        document.body.appendChild(root);

        // Event listeners
        fab.addEventListener('click', function () {
            setOpenState(panel.hidden);
        });

        closeBtn.addEventListener('click', function () {
            setOpenState(false);
            fab.focus({preventScroll: true});
        });

        sendBtn.addEventListener('click', sendMessage);

        // A Korean IME may finish composition before keyup. Submit on a separate Enter keydown.
        let composing = false;
        input.addEventListener('compositionstart', () => { composing = true; });
        input.addEventListener('compositionend', () => { composing = false; });
        input.addEventListener('keydown', function (event) {
            if (event.key === 'Enter' && !event.shiftKey && !event.repeat &&
                !composing && !event.isComposing && event.keyCode !== 229) {
                event.preventDefault();
                sendMessage();
            }
        });

        // Listen for language changes to update UI text
        if (typeof window.i18n !== 'undefined' && window.i18n.onLanguageChange) {
            window.i18n.onLanguageChange(function (newLang) {
                // Update title
                var newTitle = getTranslation('chat_title') || 'AI 의료 상담';
                title.textContent = newTitle;
                
                // Update placeholder
                var newPlaceholder = getTranslation('chat_placeholder') || '증상이나 궁금한 점을 입력하세요.';
                input.placeholder = newPlaceholder;
                
                // Update close button label
                var newCloseLabel = getTranslation('chat_close_btn') || '채팅 닫기';
                closeBtn.setAttribute('aria-label', newCloseLabel);
                
                // If chat panel is open, refresh the messages in the new language
                if (!panel.hidden) {
                    messages.innerHTML = '';
                    
                    // Add fresh greeting in new language
                    var newGreeting = getTranslation('chat_greeting') || '안녕하세요. AI 의료 상담입니다. 현재 불편한 증상이나 궁금한 점을 입력해 주세요.';
                    greetingRow = appendMessage('ai', newGreeting);
                    
                    // Check API key status and show message if needed
                    if (!apiKeyConfigured) {
                        var newApiMsg = '채팅 서비스 설정을 확인해 주세요. 관리자에게 문의해 주세요.';
                        appendMessage('ai', newApiMsg);
                    }
                }
            });
        }

        maybeOffsetForFloatingThemeButton();
    }

    // Wait for DOM to be ready before initializing
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initializeChat);
    } else {
        initializeChat();
    }
})();
