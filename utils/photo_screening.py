"""Local image classification HTTP endpoint for the selected skin/scalp model."""
import io
import json
import os
import subprocess
import threading

from flask import Blueprint, current_app, jsonify, request
from PIL import Image

from . import photo_models, screening_exam

routes = Blueprint('photo_screening', __name__)
worker_slot = threading.BoundedSemaphore(1)


@routes.post('/api/screening/classify/<modality>')
def classify(modality):
    if modality not in photo_models.DEFAULTS:
        return jsonify(message='지원하지 않는 검사입니다.'), 404
    choice = photo_models.selected_id(modality)
    role = request.form.get('camera_role')
    if role is not None:
        model = photo_models.capture_models(modality).get(role)
        if model is None:
            return jsonify(message='선택한 장비의 모델을 사용할 수 없습니다.'), 409
        choice = model['id']
    if request.form.get('model_id') != choice:
        return jsonify(message='모델 설정이 바뀌었습니다. 촬영 화면을 새로고침해 주세요.'), 409
    try:
        photo_models.validate_choice(modality, choice)
    except ValueError:
        return jsonify(message='선택한 모델을 사용할 수 없습니다.'), 503
    if choice == 'off':
        return jsonify(message='이 검사 모델이 꺼져 있습니다.'), 409
    upload = request.files.get('image')
    if not upload:
        return jsonify(message='검사 이미지를 선택해 주세요.'), 400
    data = upload.read(12 * 1024 * 1024 + 1)
    if len(data) > 12 * 1024 * 1024:
        return jsonify(message='12 MB 이하 이미지를 사용해 주세요.'), 413
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ('JPEG', 'PNG', 'WEBP') or image.width * image.height > 24000000:
                raise ValueError()
            image.verify()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return jsonify(message='2400만 화소 이하의 JPG, PNG 또는 WebP 이미지를 확인해 주세요.'), 400
    if not worker_slot.acquire(blocking=False):
        return jsonify(message='다른 이미지를 분석 중입니다. 잠시 후 다시 시도해 주세요.'), 429
    try:
        exam_id = request.form.get('exam_id')
        ticket = screening_exam.begin_http_analysis(exam_id, modality)
        run = subprocess.run(
            [str(photo_models.worker_python()), '-m', 'utils.photo_inference', choice],
            input=data, capture_output=True, cwd=photo_models.ROOT, timeout=90, check=True,
            env={**os.environ, 'CUDA_VISIBLE_DEVICES': '-1', 'TF_CPP_MIN_LOG_LEVEL': '3',
                 'TF_NUM_INTRAOP_THREADS': '2', 'TF_NUM_INTEROP_THREADS': '1',
                 'OPENBLAS_NUM_THREADS': '1'},
        )
        result = json.loads(run.stdout)
        ref = {}
        if ticket:
            source = 'camera' if request.form.get('capture_source') == 'camera' else 'upload'
            entry = screening_exam.photo_entry(modality, result, data, source)
            ref = screening_exam.finish_analysis(exam_id, modality, ticket, entry)
        return jsonify(status='ok', result=result, **ref)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        current_app.logger.error('Photo classifier %s failed (%s)', choice, type(exc).__name__)
        return jsonify(message='이미지 분석에 실패했습니다. 이미지와 모델 설치 상태를 확인해 주세요.'), 503
    finally:
        worker_slot.release()
