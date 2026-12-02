"""Render only the session-owned exam revision requested by the kiosk."""
import base64

from flask import Blueprint, Response, current_app, jsonify, request
from .screening_exam import ExamConflict, current, report_snapshot
from .screening_report import RenderError, html_to_pdf, report_html

report_routes = Blueprint('screening_documents', __name__)


def render_current_report(bundle):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get('exam_id'), str) or type(body.get('version')) is not int:
        return jsonify(message='현재 검사와 결과 버전을 확인해 주세요.'), 400
    try:
        snapshot = report_snapshot(body['exam_id'], body['version'])
        if not snapshot['entries']:
            return jsonify(message='보고서에 표시할 검사 결과가 없습니다.'), 422
        html = report_html(snapshot)
        pdf = html_to_pdf(html)
        # A retake or a new user can supersede this snapshot while Chromium prints.
        current(snapshot['exam_id'], snapshot['version'])
    except ExamConflict:
        return jsonify(message='검사가 변경되었거나 종료되었습니다. 현재 검사 결과를 다시 열어 주세요.'), 409
    except (RenderError, OSError, ValueError, TypeError, KeyError):
        current_app.logger.exception('Current screening document failed to render')
        return jsonify(message='보고서를 준비하지 못했습니다. 잠시 후 다시 시도해 주세요.'), 503
    if bundle:
        response = jsonify(exam_id=snapshot['exam_id'], version=snapshot['version'],
                           modalities=[e['modality'] for e in snapshot['entries']],
                           opinion_status=snapshot['opinion']['status'], html=html,
                           pdf=base64.b64encode(pdf).decode('ascii'))
    else:
        response = Response(pdf, mimetype='application/pdf',
                            headers={'Content-Disposition': 'inline; filename="MediFlow-screening-report.pdf"'})
    response.headers['Cache-Control'] = 'no-store'
    return response


@report_routes.post('/api/screening/report-document')
def report_document():
    return render_current_report(bundle=True)


def download_report():
    return render_current_report(bundle=False)
