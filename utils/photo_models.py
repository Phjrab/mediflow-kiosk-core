"""Model contracts shared by the kiosk settings, capture flow and inference worker."""
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / 'config/photo_models.json').read_text(encoding='utf-8'))
MODELS = {model['id']: model for model in CATALOG['models']}
DEFAULTS = {'skin': 'web_skin-v2', 'scalp': 'hair-6class-performance-v1'}
SETTING_KEYS = {'skin': 'SKIN_SCREENING_MODEL', 'scalp': 'SCALP_SCREENING_MODEL'}


def model_path(model):
    return ROOT / 'runtime/photo_models' / (model['id'] + '.keras')


def worker_python():
    return Path(os.environ.get('PHOTO_MODEL_PYTHON', ROOT / 'runtime/photo-worker/bin/python'))


def installed(model):
    try:
        return os.access(worker_python(), os.X_OK) and model_path(model).stat().st_size == model['bytes']
    except OSError:
        return False


def verify_model(model):
    digest = hashlib.sha256()
    with model_path(model).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest() != model['sha256']:
        raise ValueError('모델 파일 검증에 실패했습니다.')


def selected_id(modality):
    return os.environ.get(SETTING_KEYS[modality], DEFAULTS[modality])


def validate_choice(modality, choice):
    if choice == 'off':
        return
    model = MODELS.get(choice) if isinstance(choice, str) else None
    if not model or model['modality'] != modality or not installed(model):
        raise ValueError('이 검사에서 사용할 수 없는 모델입니다.')


def choices():
    return {modality: {
        'selected': selected_id(modality),
        'options': [
            {**{k: m[k] for k in ('id', 'title', 'description', 'classes', 'size')},
             'available': installed(m)}
            for m in MODELS.values() if m['modality'] == modality
        ],
    } for modality in DEFAULTS}


def capture_models(modality):
    selected = MODELS.get(selected_id(modality))
    if not selected or selected['modality'] != modality or not installed(selected):
        return {}
    by_role = {selected['camera_role']: selected}
    if modality == 'skin':
        for preferred in ('web_skin-v2', 'skin-camera', 'skin-v1', 'web_skin-v1'):
            candidate = MODELS[preferred]
            if candidate['camera_role'] not in by_role and installed(candidate):
                by_role[candidate['camera_role']] = candidate
    return by_role


def capture_config(model):
    return dict(model_id=model['id'], model_name=model['title'], classes=model['classes'],
                camera_role=model['camera_role'], capture_label=model['title'].split(' · ')[0],
                short_description=model['description'])


def apply_choices(payload):
    for item in payload.get('modalities', []):
        modality = item.get('id')
        if modality not in DEFAULTS:
            continue
        models = capture_models(modality)
        if not models:
            item.update(model_status='not_configured', classes=[])
            continue
        options = [capture_config(model) for model in models.values()]
        item.update(model_status='ready', **options[0])
        if modality == 'skin':
            item['capture_options'] = options
    return payload
