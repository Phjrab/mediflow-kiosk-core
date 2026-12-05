(function () {
    'use strict';
    const host = document.getElementById('report-content');
    const preview = host.attachShadow({mode: 'open'});
    const frame = document.getElementById('report-print-frame');
    const save = document.getElementById('save-pdf');
    const print = document.getElementById('print-report');
    const retry = document.getElementById('retry-pdf');
    const status = document.getElementById('report-state');
    let sequence = 0;
    let pdfUrl = '';
    let ready = null;

    function reference() {
        return {exam_id: sessionStorage.getItem('screening_exam_id'),
                version: Number(sessionStorage.getItem('screening_exam_version'))};
    }

    function sameReference(ref) {
        const current = reference();
        return current.exam_id === ref.exam_id && current.version === ref.version;
    }

    function reset() {
        ready = null;
        save.hidden = print.hidden = retry.hidden = true;
        save.removeAttribute('href');
        preview.replaceChildren();
        frame.removeAttribute('srcdoc');
        if (pdfUrl) URL.revokeObjectURL(pdfUrl);
        pdfUrl = '';
    }

    async function post(path, body) {
        const response = await fetch('/api/screening/' + path, {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(body), cache: 'no-store'
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || '현재 검사 결과를 불러오지 못했습니다.');
        return data;
    }

    function showHtml(html) {
        // Insert the report into the page's scroll flow. Its CSS stays local to the report.
        const parsed = new DOMParser().parseFromString(html, 'text/html');
        const shell = parsed.querySelector('.shell');
        if (!shell?.querySelector('.paper')) throw new Error('표시할 보고서 본문이 없습니다.');
        const theme = document.createElement('style');
        theme.textContent = Array.from(parsed.head.querySelectorAll('style'), tag =>
            tag.textContent.replace(/:root\b/g, ':host')
        ).join('\n') + '\n:host { display:block; color:var(--text); font-family:var(--font-ui); line-height:normal; }';
        preview.replaceChildren(theme, document.importNode(shell, true));
    }

    function preparePrint(html) {
        return new Promise((resolve, reject) => {
            frame.onload = async () => {
                const doc = frame.contentDocument;
                if (!doc?.querySelector('.paper')) return;
                try {
                    await Promise.all(Array.from(doc.images, img => img.decode()));
                    if (doc.fonts) await doc.fonts.ready;
                    resolve();
                } catch { reject(new Error('인쇄할 사진을 읽지 못했습니다.')); }
            };
            frame.srcdoc = html;
        });
    }

    async function waitForOpinion(ref, active) {
        // Another tab may already be generating the interpretation for this revision.
        const until = Date.now() + 120000;
        while (active() && Date.now() < until) {
            await new Promise(resolve => setTimeout(resolve, 1500));
            if (!active()) return;
            const response = await fetch('/api/screening/current?exam_id=' + encodeURIComponent(ref.exam_id), {cache:'no-store'});
            if (!response.ok) throw new Error('현재 검사 결과를 다시 열어 주세요.');
            const data = await response.json();
            if (data.version !== ref.version) throw new Error('검사가 변경되었습니다. 현재 검사 결과를 다시 열어 주세요.');
            if (data.opinion.status !== 'pending') {
                if (active()) await loadReport();
                return;
            }
        }
        if (active()) {
            status.textContent = '종합 소견 생성이 지연되고 있습니다.';
            retry.textContent = '종합 소견 확인';
            retry.hidden = false;
        }
    }

    async function loadReport(retryOpinion = false) {
        const ticket = ++sequence;
        const ref = reference();
        const active = () => ticket === sequence && sameReference(ref);
        reset();
        if (!ref.exam_id || !ref.version) {
            status.textContent = '현재 검사와 연결된 분석 결과가 없습니다. 새 검사에서 보고서를 발행할 수 있습니다.';
            return;
        }
        try {
            status.textContent = '이번 검사 결과와 문진으로 종합 소견을 준비하고 있습니다.';
            try { await post('opinion', {...ref, retry: retryOpinion}); }
            catch { /* Results remain available; the snapshot carries the opinion status. */ }
            if (!active()) return;
            status.textContent = '이번 검사 보고서를 준비하고 있습니다.';
            const data = await post('report-document', ref);
            if (!active()) return;
            if (data.exam_id !== ref.exam_id || data.version !== ref.version) {
                throw new Error('현재 검사 버전을 다시 확인해 주세요.');
            }
            document.getElementById('eye-report').hidden = !data.modalities.includes('eye');
            showHtml(data.html);
            if (data.opinion_status === 'pending') {
                status.textContent = '검사 결과를 표시했습니다. 종합 소견을 준비하고 있습니다.';
                await waitForOpinion(ref, active);
                return;
            }
            await preparePrint(data.html);
            if (!active()) return;
            const bytes = Uint8Array.from(atob(data.pdf), char => char.charCodeAt(0));
            pdfUrl = URL.createObjectURL(new Blob([bytes], {type:'application/pdf'}));
            save.href = pdfUrl;
            save.hidden = print.hidden = false;
            ready = ref;
            status.textContent = data.modalities.map(kind => ScreeningFlow.LABELS[kind]).join(' · ') + ' 검사 결과';
            if (data.opinion_status === 'failed') {
                retry.textContent = '종합 소견 다시 생성';
                retry.hidden = false;
            }
        } catch (error) {
            if (!active()) return;
            status.textContent = error.message || '보고서를 열지 못했습니다.';
            retry.textContent = '다시 불러오기';
            retry.hidden = false;
        }
    }

    retry.addEventListener('click', () => loadReport(retry.textContent === '종합 소견 다시 생성'));
    print.addEventListener('click', () => {
        if (ready && sameReference(ready)) frame.contentWindow.print();
        else loadReport();
    });
    save.addEventListener('click', event => {
        if (ready && sameReference(ready)) return;
        event.preventDefault();
        loadReport();
    });
    window.addEventListener('pagehide', () => { ++sequence; reset(); });
    window.addEventListener('pageshow', event => { if (event.persisted) loadReport(); });
    loadReport();
})();
