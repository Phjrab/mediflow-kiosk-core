"""Print the existing eye report template using only the current screening session."""
import base64
import io
import math
import shutil
import subprocess
import tempfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from threading import BoundedSemaphore

from flask import render_template
from PIL import Image
from .photo_models import MODELS

LABELS = {'eye': '안구', 'skin': '피부', 'scalp': '두피'}
ROLES = {'webcam': '웹캠', 'usb_microscope': 'USB 현미경', 'smartphone': '스마트폰'}
STATIC = Path(__file__).resolve().parents[1] / 'web/static'
PRINT_SLOT = BoundedSemaphore(1)


class RenderError(RuntimeError):
    pass


def short_text(value, limit):
    return ' '.join(str(value or '').split())[:limit]


def report_photo(data):
    if not data:
        return None
    prefix, _, encoded = data.partition(',')
    if prefix not in ('data:image/jpeg;base64', 'data:image/png;base64', 'data:image/webp;base64') or len(encoded) > 7_000_000:
        raise ValueError('invalid image')
    with Image.open(io.BytesIO(base64.b64decode(encoded, validate=True))) as photo:
        if photo.format not in ('JPEG', 'PNG', 'WEBP') or photo.width * photo.height > 24_000_000:
            raise ValueError('invalid image')
        photo.thumbnail((1000, 800))
        output = io.BytesIO()
        photo.convert('RGB').save(output, 'JPEG', quality=86)
        return 'data:image/jpeg;base64,' + base64.b64encode(output.getvalue()).decode('ascii')


def score_value(value, maximum):
    if type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= maximum:
        raise ValueError('invalid score')
    return value


def page_data(entry):
    kind = entry['modality']
    result = entry['result']
    symptoms = entry.get('symptoms')
    page = dict(label=LABELS[kind], image=report_photo(entry.get('image')),
                symptoms=[short_text(s, 25) for s in symptoms[:8] if s] if isinstance(symptoms, list) else [],
                source={'camera': '카메라 촬영', 'upload': '이미지 업로드'}.get(entry.get('source'), '입력 방식 미기록'))
    rows = []
    if kind == 'eye':
        page['eye_photos'] = []
        images = entry.get('eye_images') or {}
        for key, side in [('left_eye', '좌안'), ('right_eye', '우안')]:
            eye = result.get(key)
            if not eye:
                continue
            if images.get(key):
                page['eye_photos'].append((side, report_photo(images[key])))
            value = eye.get('confidence')
            if 'class' in eye:
                score = score_value(value, 100)
            elif 'disease_class' in eye:
                score = 100 * score_value(value, 1)
            else:
                # Older records lack a unit. Values above one are unambiguously percent.
                score = score_value(value, 100) if value is not None and value > 1 else None
            rows.append((side + ' · ' + short_text(eye['disease'], 35), score))
        if not rows:
            raise ValueError('empty eye result')
        page.update(model='안구 AI 분류', device='안구 영상', note='')
    else:
        model = MODELS[result['model_id']]
        scores = result['scores']
        if model['modality'] != kind or set(scores) != set(model['classes']):
            raise ValueError('invalid classifier result')
        rows = sorted(((item, 100 * score_value(scores[item], 1)) for item in model['classes']), key=lambda row: -row[1])
        note = '이 모델의 분류 항목에는 정상 또는 양호가 포함되지 않습니다.' if not {'정상', '양호'}.intersection(scores) else ''
        page.update(model=model['title'], device=ROLES[model['camera_role']], note=note)
    page['rows'] = rows
    page['summary'] = ' / '.join(row[0] for row in rows) if kind == 'eye' else '최고 점수 항목 · ' + rows[0][0]
    return page


@lru_cache(maxsize=1)
def print_tokens():
    css = (STATIC / 'css/mediflow-tokens.css').read_text(encoding='utf-8')
    font = base64.b64encode((STATIC / 'fonts/suit/SUIT-Variable.woff2').read_bytes()).decode('ascii')
    return css.replace('../fonts/suit/SUIT-Variable.woff2', 'data:font/woff2;base64,' + font)


def report_html(snapshot):
    entries, profile = snapshot['entries'], snapshot['profile']
    if not isinstance(entries, list) or not 1 <= len(entries) <= len(LABELS):
        raise ValueError('invalid report')
    ids = [entry['modality'] for entry in entries]
    if len(set(ids)) != len(ids) or any(key not in LABELS for key in ids):
        raise ValueError('invalid modalities')
    profile = profile or {}
    patient = {key: short_text(profile.get(key), limit) or '미기록'
               for key, limit in [('user_id', 48), ('age', 8), ('gender', 16)]}
    pages = [page_data(entry) for entry in entries]
    return render_template('report_pdf.html', screening_pages=pages, patient=patient,
                           issued=datetime.fromisoformat(snapshot['issued']).strftime('%Y-%m-%d %H:%M'), print_tokens=print_tokens(),
                           opinion=snapshot['opinion'], exam_id=snapshot['exam_id'],
                           result_version=snapshot['version'])


def html_to_pdf(html):
    if not PRINT_SLOT.acquire(timeout=5):
        raise RenderError('report renderer busy')
    try:
        browser = shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome')
        if not browser:
            raise RenderError('chromium unavailable')
        try:
            # The Chromium snap can only read files in its sandbox-visible home.
            snap = Path.home() / 'snap/chromium/common'
            with tempfile.TemporaryDirectory(dir=snap if snap.is_dir() else None) as tmp:
                root = Path(tmp)
                source, target = root / 'report.html', root / 'report.pdf'
                source.write_text(html, encoding='utf-8')
                subprocess.run([browser, '--headless', '--disable-gpu', '--disable-dev-shm-usage',
                                '--no-first-run', '--disable-background-networking', '--no-pdf-header-footer',
                                '--user-data-dir=' + str(root / 'profile'), '--print-to-pdf=' + str(target),
                                source.as_uri()], check=True, timeout=35, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
                document = target.read_bytes()
                if not document.startswith(b'%PDF'):
                    raise RenderError('invalid renderer output')
                return document
        except (OSError, subprocess.SubprocessError) as exc:
            raise RenderError('report renderer unavailable') from exc
    finally:
        PRINT_SLOT.release()
