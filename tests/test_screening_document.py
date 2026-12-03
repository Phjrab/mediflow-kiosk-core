"""Report content, access and in-flight revision guards (synthetic exam, no printer)."""
import base64
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask
from PIL import Image
from utils import screening_exam as exams
from utils.photo_models import MODELS
from utils.screening_report_routes import download_report, report_routes


class ScreeningDocumentTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(__file__).resolve().parents[1]
        app = Flask(__name__, template_folder=str(root / 'web/templates'))
        app.config.update(TESTING=True, SECRET_KEY='test-session',
                          SCREENING_EXAM_DB=str(Path(self.directory.name) / 'exam.sqlite'))
        app.register_blueprint(report_routes)
        app.add_url_rule('/api/screening/report.pdf', view_func=download_report, methods=['POST'])
        self.client = app.test_client()
        self.other = app.test_client()
        with app.test_request_context():
            self.ref = exams.record_survey('subject', 'sample-0000', {
                'screening_types': ['skin'], 'age': 39, 'skin': {'symptoms': ['가려움']}})
            exam_id = self.ref['exam_id']
            ticket = exams.begin_analysis(exam_id, 'skin')
            pic = io.BytesIO()
            Image.new('RGB', (24, 48)).save(pic, 'JPEG')
            model = MODELS['skin-v1']
            scores = {name: float(name == '흑색점') for name in model['classes']}
            entry = exams.photo_entry('skin', {
                'model_id': model['id'], 'scores': scores, 'top_class': '흑색점'}, pic.getvalue(), 'upload')
            self.ref = exams.finish_analysis(exam_id, 'skin', ticket, entry)
            _, token, _ = exams.claim_opinion(exam_id, self.ref['version'])
            self.opinion = '이번 검사에서는 흑색점으로 분류되었고 문진에 가려움이 기록되었습니다.'
            exams.save_opinion(exam_id, self.ref['version'], token, {'status': 'ready', 'text': self.opinion})
            from flask import session
            owner = session['screening_owner']
        with self.client.session_transaction() as session:
            session['screening_owner'] = owner

    def test_visible_and_printable_report_derive_from_one_render(self):
        with patch('utils.screening_report_routes.html_to_pdf', return_value=b'%PDF-test') as printer:
            response = self.client.post('/api/screening/report-document', json=self.ref)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        html, = printer.call_args.args
        self.assertEqual(data['html'], html)
        self.assertEqual(base64.b64decode(data['pdf']), b'%PDF-test')
        self.assertEqual(data['version'], self.ref['version'])
        for value in ('흑색점', '가려움', self.opinion, 'data:image/jpeg;base64,', self.ref['exam_id']):
            self.assertIn(value, html)
        self.assertEqual(data['opinion_status'], 'ready')

    def test_other_owner_or_forged_results_cannot_export(self):
        for url in ('/api/screening/report-document', '/api/screening/report.pdf'):
            self.assertEqual(self.other.post(url, json=self.ref).status_code, 409)
            self.assertEqual(self.client.post(url, json={'entries': ['invented']}).status_code, 400)

    def test_retake_while_rendering_discards_completed_old_document(self):
        def retake(_html):
            exams.begin_analysis(self.ref['exam_id'], 'skin')
            return b'%PDF-old'
        with patch('utils.screening_report_routes.html_to_pdf', side_effect=retake):
            response = self.client.post('/api/screening/report-document', json=self.ref)
        self.assertEqual(response.status_code, 409)
        self.assertNotIn('pdf', response.get_json())


if __name__ == '__main__':
    unittest.main()
