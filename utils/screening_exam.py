"""Short-lived server-owned snapshots for the screening currently open in a kiosk."""
import base64
import io
import json
import math
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from flask import after_this_request, current_app, session
from PIL import Image, ImageOps
from werkzeug.exceptions import Conflict
from .photo_models import MODELS

MAX_AGE = 24 * 3600
MODALITIES = ('eye', 'skin', 'scalp')


class ExamConflict(Conflict):
    description = '검사 정보가 변경되었습니다. 현재 검사 결과를 다시 열어 주세요.'


@contextmanager
def database():
    path = Path(current_app.config.get('SCREENING_EXAM_DB') or
                Path(__file__).resolve().parents[1] / 'runtime/private-screening/current.sqlite')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # This private store contains submitted survey answers and small report images.
    os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600))
    conn = sqlite3.connect(path, timeout=8)
    try:
        conn.execute('CREATE TABLE IF NOT EXISTS current_exam (id TEXT PRIMARY KEY, owner TEXT UNIQUE, updated INTEGER, document TEXT)')
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('DELETE FROM current_exam WHERE updated < ?', (time.time() - MAX_AGE,))
        yield conn
        conn.commit()
    finally:
        conn.close()


def _get(conn, exam_id, version=None):
    if not isinstance(exam_id, str) or not (1 <= len(exam_id) <= 64):
        raise ExamConflict()
    row = conn.execute('SELECT document FROM current_exam WHERE id=? AND owner=?',
                       (exam_id, session.get('screening_owner'))).fetchone()
    if not row:
        raise ExamConflict()
    doc = json.loads(row[0])
    if version is not None and (type(version) is not int or version != doc['version']):
        raise ExamConflict()
    return doc


def _save(conn, doc):
    conn.execute('UPDATE current_exam SET updated=?,document=? WHERE id=?',
                 (int(time.time()), json.dumps(doc, ensure_ascii=False), doc['exam_id']))


def _changed(doc):
    doc['version'] += 1
    doc['issued'] = datetime.now().astimezone().isoformat(timespec='seconds')
    doc['opinion'] = {'status': 'pending', 'text': ''}
    doc['turns'] = []
    doc.pop('generation', None)


def record_survey(user_hash, identifier, survey, exam_id=None):
    owner = session.get('screening_owner') or secrets.token_urlsafe(24)
    session['screening_owner'] = owner
    if session.get('screening_subject') not in (None, user_hash):
        raise ExamConflict()
    with database() as conn:
        if exam_id:
            doc = _get(conn, exam_id)
            if doc['subject'] != user_hash:
                raise ExamConflict()
        else:
            doc = {'exam_id': secrets.token_urlsafe(24), 'version': 0, 'subject': user_hash,
                   'entries': {}, 'tickets': {}}
            conn.execute('INSERT OR REPLACE INTO current_exam VALUES(?,?,?,?)',
                         (doc['exam_id'], owner, int(time.time()), '{}'))
        doc['survey'] = survey
        doc['plan'] = survey.get('screening_types') or ['eye']
        doc['entries'] = {k: v for k, v in doc['entries'].items() if k in doc['plan']}
        doc['tickets'] = {}
        doc['profile'] = {'user_id': '***' + identifier[-4:] if len(identifier) >= 4 else '등록 사용자',
                          'age': survey.get('age'), 'gender': survey.get('gender')}
        _changed(doc)
        _save(conn, doc)
        return reference(doc)


def change_identity(subject):
    old = session.get('screening_owner')
    if old:
        with database() as conn:
            conn.execute('DELETE FROM current_exam WHERE owner=?', (old,))
    session['screening_owner'] = secrets.token_urlsafe(24)
    session['screening_subject'] = subject


def end_exam(exam_id):
    if isinstance(exam_id, str):
        with database() as conn:
            conn.execute('DELETE FROM current_exam WHERE id=? AND owner=?',
                         (exam_id, session.get('screening_owner')))


def reference(doc):
    return {'exam_id': doc['exam_id'], 'version': doc['version']}


def begin_analysis(exam_id, kind, subject=None):
    if not exam_id:  # Standalone historical clients still receive their classifier result.
        return None
    with database() as conn:
        doc = _get(conn, exam_id)
        if kind not in doc['plan'] or (subject is not None and subject != doc['subject']):
            raise ExamConflict()
        token = secrets.token_hex(12)
        doc['tickets'][kind] = token
        _changed(doc)
        _save(conn, doc)
        return token


def begin_http_analysis(exam_id, kind, subject=None):
    ticket = begin_analysis(exam_id, kind, subject)
    if ticket is None:
        return None

    @after_this_request
    def finish_if_failed(response):
        # A soft "no eye detected" response also invalidates an earlier reading.
        # Keep the new reference usable so other completed modalities can be printed.
        if response.is_json:
            data = response.get_json(silent=True)
            if isinstance(data, dict) and data.get('version') is None:
                ref = fail_analysis(exam_id, kind, ticket)
                if ref:
                    response.set_data(current_app.json.dumps({**data, **ref}))
        return response
    return ticket


def fail_analysis(exam_id, kind, ticket):
    with database() as conn:
        try:
            doc = _get(conn, exam_id)
        except ExamConflict:
            return {}
        if doc['tickets'].get(kind) != ticket:
            return {}
        del doc['tickets'][kind]
        doc['entries'].pop(kind, None)
        _changed(doc)
        _save(conn, doc)
        return reference(doc)


def _image(photo):
    pic = photo.convert('RGB')
    pic.thumbnail((840, 630))
    out = io.BytesIO()
    pic.save(out, 'JPEG', quality=80)
    return 'data:image/jpeg;base64,' + base64.b64encode(out.getvalue()).decode('ascii')


def photo_entry(kind, result, image_bytes, source):
    model = MODELS[result['model_id']]
    scores = result['scores']
    labels = model['classes']
    if (model['modality'] != kind or set(scores) != set(labels)
            or any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1 for x in scores.values())):
        raise ValueError('invalid classifier response')
    index = max(range(len(labels)), key=lambda i: scores[labels[i]])
    if labels[index] != result['top_class']:
        raise ValueError('classifier label mismatch')
    with Image.open(io.BytesIO(image_bytes)) as photo:
        thumb = _image(ImageOps.exif_transpose(photo))
    return {'modality': kind, 'source': source, 'image': thumb,
            'result': {**result, 'class_id': index, 'model_revision': model['sha256'],
                       'camera_role': model['camera_role']}}


def eye_entry(analysis, img_bgr, source):
    from PIL import Image
    photo = Image.fromarray(img_bgr[:, :, ::-1])
    result, crops = {}, {}
    for side in ('left_eye', 'right_eye'):
        raw = analysis.get(side)
        if not raw:
            continue
        result[side] = {key: raw[key] for key in ('class', 'disease_class', 'disease', 'confidence') if key in raw}
        bbox = raw.get('bbox')
        if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
            x, y, r, b = map(int, bbox)
            if 0 <= x < r <= photo.width and 0 <= y < b <= photo.height:
                crops[side] = _image(photo.crop((x,y,r,b)))
    return {'modality': 'eye', 'result': result, 'source': source, 'eye_images': crops,
            'image': None if crops else _image(photo)}


def finish_analysis(exam_id, kind, ticket, entry, reset_eye_pair=False):
    if ticket is None:
        return {}
    with database() as conn:
        doc = _get(conn, exam_id)
        if doc['tickets'].get(kind) != ticket:
            raise ExamConflict()
        if kind == 'eye' and not reset_eye_pair:
            old = doc['entries'].get(kind, {})
            for field in ('result', 'eye_images'):
                prior = {k: v for k, v in old.get(field, {}).items() if k not in entry['result']}
                entry[field] = {**prior, **entry[field]}
        doc['entries'][kind] = entry
        del doc['tickets'][kind]
        _changed(doc)
        _save(conn, doc)
        return reference(doc)


def current(exam_id, version=None):
    with database() as conn:
        return _get(conn, exam_id, version)


def report_snapshot(exam_id, version):
    if type(version) is not int:
        raise ExamConflict()
    doc = current(exam_id, version)
    entries = []
    for kind in doc['plan']:
        if kind in doc['entries'] and kind not in doc['tickets']:
            entries.append({**doc['entries'][kind], 'symptoms': doc['survey'].get(kind, {}).get('symptoms', [])})
    return {**reference(doc), 'entries': entries, 'profile': doc['profile'], 'issued': doc['issued'],
            'opinion': doc['opinion'] if entries else {'status':'insufficient', 'text':''}}


def _reported(value):
    # Keep the self-reported content without identifiers typed into a notes field.
    if isinstance(value, dict):
        return {k: _reported(v) for k, v in value.items() if v not in (None, '', [])}
    if isinstance(value, list):
        return [_reported(v) for v in value[:15]]
    if isinstance(value, str):
        return re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]+|(?<!\d)0\d{1,2}[- ]?\d{3,4}[- ]?\d{4}(?!\d)', '[식별정보 생략]', value[:500])
    return value


def evidence(doc):
    findings = []
    for kind in doc['plan']:
        entry = doc['entries'].get(kind)
        if not entry or kind in doc['tickets']:
            continue
        result = entry['result']
        if kind == 'eye':
            observed = {side: {k:v for k,v in result[side].items() if k in ('disease','confidence','class','disease_class')}
                        for side in ('left_eye','right_eye') if side in result}
        else:
            observed = {'classification': result['top_class'], 'model_score': result['scores'][result['top_class']],
                        'score_unit':'classifier_output_fraction',
                        'class_id': result['class_id']}
        findings.append({'modality': kind, 'observed': observed, 'input': entry['source'],
                         'reported': _reported(doc['survey'].get(kind, {}))})
    common_fields = ('age', 'gender', 'conditions', 'smoking', 'drinking', 'other_notes')
    return {'source': 'current_server_exam', 'findings': findings,
            'reported_common': _reported({k: doc['survey'].get(k) for k in common_fields}),
            'recent_conversation': doc['turns'][-4:]}


def claim_opinion(exam_id, version, retry=False, guidance_revision=None):
    with database() as conn:
        doc = _get(conn, exam_id, version)
        if not evidence(doc)['findings']:
            return doc, None, {'status': 'insufficient', 'text': ''}
        matches = guidance_revision is None or doc['opinion'].get('guidance_revision') == guidance_revision
        if matches and (doc['opinion']['status'] == 'ready' or doc['opinion']['status'] == 'failed' and not retry):
            return doc, None, doc['opinion']
        generation = doc.get('generation', {})
        if generation.get('expires', 0) > time.time():
            return doc, None, {'status': 'pending', 'text': ''}
        token = secrets.token_hex(12)
        doc['generation'] = {'token': token, 'expires': time.time()+180}
        if guidance_revision:
            doc['generation']['guidance_revision'] = guidance_revision
        _save(conn, doc)
        return doc, token, None


def save_opinion(exam_id, version, token, opinion):
    with database() as conn:
        doc = _get(conn, exam_id, version)
        if doc.get('generation', {}).get('token') != token:
            raise ExamConflict()
        revision = doc['generation'].get('guidance_revision')
        doc['opinion'] = {**opinion, 'guidance_revision': revision} if revision else opinion
        doc.pop('generation', None)
        _save(conn, doc)


def append_turn(exam_id, version, prior_turns, question, reply):
    with database() as conn:
        doc = _get(conn, exam_id, version)
        if doc['turns'] != prior_turns:
            raise ExamConflict()
        doc['turns'] = (prior_turns + [{'question': _reported(question), 'answer': reply[:1200]}])[-4:]
        _save(conn, doc)
