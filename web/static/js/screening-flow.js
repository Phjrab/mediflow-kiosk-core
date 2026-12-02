(function () {
    'use strict';

    const ORDER = ['eye', 'skin', 'scalp'];
    const LABELS = { eye: '안구', skin: '피부', scalp: '두피' };
    const KEYS = {
        plan: 'screening_plan',
        completed: 'screening_completed',
        active: 'screening_active_modality',
        config: 'screening_config_cache'
    };

    function readJson(key, fallback) {
        try {
            const value = sessionStorage.getItem(key);
            return value ? JSON.parse(value) : fallback;
        } catch (error) {
            return fallback;
        }
    }

    function normalize(values) {
        const requested = Array.isArray(values) ? values : [];
        return ORDER.filter((id) => requested.includes(id));
    }

    function getPlan() {
        return normalize(readJson(KEYS.plan, []));
    }

    function setPlan(values) {
        const plan = normalize(values);
        sessionStorage.setItem(KEYS.plan, JSON.stringify(plan));
        return plan;
    }

    function getCompleted() {
        return normalize(readJson(KEYS.completed, []));
    }

    function setCompleted(values) {
        const completed = normalize(values);
        sessionStorage.setItem(KEYS.completed, JSON.stringify(completed));
        return completed;
    }

    function getActive() {
        const active = sessionStorage.getItem(KEYS.active) || '';
        return ORDER.includes(active) ? active : '';
    }

    function setActive(modality) {
        if (ORDER.includes(modality)) {
            sessionStorage.setItem(KEYS.active, modality);
        } else {
            sessionStorage.removeItem(KEYS.active);
        }
    }

    function begin(values) {
        const priorExam = sessionStorage.getItem('screening_exam_id');
        if (priorExam) {
            sessionStorage.removeItem('eye_last_upload_' + priorExam);
            const endBody = new Blob([JSON.stringify({exam_id: priorExam})], {type:'application/json'});
            navigator.sendBeacon('/api/screening/end', endBody);
        }
        const plan = setPlan(values);
        setCompleted([]);
        setActive(plan[0] || '');
        // The eye capture page also reads its legacy local cache.
        for (const key of ['bilateral_analysis', 'bilateral_capture', 'eye_analysis_L', 'eye_analysis_R', 'eye_photo_L', 'eye_photo_R']) {
            sessionStorage.removeItem(key);
            localStorage.removeItem(key);
        }
        sessionStorage.removeItem('screening_survey');
        sessionStorage.removeItem('screening_exam_id');
        sessionStorage.removeItem('screening_exam_version');
        ORDER.forEach((id) => {
            sessionStorage.removeItem('screening_device_' + id);
            sessionStorage.removeItem(`screening_prediction_${id}`);
            sessionStorage.removeItem(`screening_capture_${id}`);
            sessionStorage.removeItem(`screening_capture_source_${id}`);
            sessionStorage.removeItem(`screening_result_${id}_status`);
        });
        return plan;
    }

    function acceptSurvey(data) {
        if (!data.exam_id || !Number.isInteger(data.version)) return false;
        sessionStorage.setItem('screening_exam_id', data.exam_id);
        sessionStorage.setItem('screening_exam_version', String(data.version));
        return true;
    }

    function acceptVersion(data) {
        const id = sessionStorage.getItem('screening_exam_id');
        if (!id && !data.exam_id) return true;
        if (!id || id !== data.exam_id || !Number.isInteger(data.version) ||
            data.version < Number(sessionStorage.getItem('screening_exam_version'))) return false;
        sessionStorage.setItem('screening_exam_version', String(data.version));
        return true;
    }

    function markCompleted(modality) {
        if (!ORDER.includes(modality)) return getCompleted();
        const completed = getCompleted();
        if (!completed.includes(modality)) completed.push(modality);
        return setCompleted(completed);
    }

    function markPending(modality) {
        return setCompleted(getCompleted().filter(id => id !== modality));
    }

    function nextPending() {
        const completed = getCompleted();
        return getPlan().find((id) => !completed.includes(id)) || '';
    }

    function routeFor(modality) {
        return modality === 'eye' ? '/capture' : '/screening/capture';
    }

    function goTo(modality) {
        if (!ORDER.includes(modality)) {
            window.location.href = '/screening/summary';
            return;
        }
        setActive(modality);
        window.location.href = routeFor(modality);
    }

    function continueFlow() {
        const next = nextPending();
        if (next) {
            goTo(next);
        } else {
            setActive('');
            window.location.href = '/screening/summary';
        }
    }

    async function getConfig() {
        try {
            const response = await fetch('/api/screening/config', { cache: 'no-store' });
            const payload = await response.json();
            if (!response.ok || payload.status !== 'ok') throw new Error('config unavailable');
            sessionStorage.setItem(KEYS.config, JSON.stringify(payload));
            return payload;
        } catch (error) {
            // A saved capability snapshot cannot authorize a new screening.
            // Keep the old preference/state keys compatible, but fail closed.
            throw error;
        }
    }

    window.ScreeningFlow = {
        ORDER,
        LABELS,
        begin,
        acceptSurvey,
        acceptVersion,
        continueFlow,
        getActive,
        getCompleted,
        getConfig,
        getPlan,
        goTo,
        markCompleted,
        markPending,
        nextPending,
        routeFor,
        setActive
    };
})();
