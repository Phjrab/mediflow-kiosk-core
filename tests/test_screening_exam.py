"""Synthetic regression coverage for revision-scoped reports and LLM grounding."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from flask import Flask, session
from PIL import Image

from utils import screening_exam as exam, screening_guidance as guidance
from utils.photo_models import MODELS


class ScreeningExamTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        app = Flask(__name__)
        app.secret_key = 'synthetic-secret'
        app.config['SCREENING_EXAM_DB'] = str(Path(self.tmp.name)/'current.sqlite')
        self.ctx = app.test_request_context('/')
        self.ctx.push()
        self.addCleanup(self.ctx.pop)
        self.img = io.BytesIO()
        Image.new('RGB', (12, 16)).save(self.img, 'PNG')

    def survey(self, types=('skin',), symptoms=('가려움',), duration='2주'):
        return exam.record_survey('test-subject', 'synthetic@example.test', {
            'screening_types':list(types), 'age':22, 'gender':'응답하지 않음',
            'skin':{'body_site':'팔','symptoms':list(symptoms),'duration':duration}})

    def entry(self, label, model_id='skin-v1'):
        model = MODELS[model_id]
        scores = {key: .91 if key == label else .09/(len(model['classes'])-1) for key in model['classes']}
        return exam.photo_entry(model['modality'],{'model_id':model_id,'top_class':label,'scores':scores},
                                self.img.getvalue(),'upload')

    def save(self, ref, entry):
        kind = entry['modality']
        token = exam.begin_analysis(ref['exam_id'],kind)
        return exam.finish_analysis(ref['exam_id'],kind,token,entry)

    def test_manifest_and_prompt_only_smaller_or_larger_true_winner(self):
        for label,index in [('흑색점',9),('광선각화증',0)]:
            ref = self.save(self.survey(), self.entry(label))
            snapshot = exam.report_snapshot(**args(ref))
            record = snapshot['entries'][0]['result']
            self.assertEqual((record['class_id'],record['top_class']),(index,label))
            self.assertEqual(record['model_revision'],MODELS['skin-v1']['sha256'])
            self.assertEqual(record['top_class'], max(record['scores'],key=record['scores'].get))
            doc = exam.current(**args(ref))
            context = exam.evidence(doc)
            self.assertEqual(context['findings'][0]['observed']['classification'],label)
            self.assertEqual(context['findings'][0]['reported']['duration'],'2주')
            prompt = guidance.prompt(context)
            self.assertNotIn('광선각화증' if label=='흑색점' else '흑색점', prompt)
            self.assertNotIn('synthetic@example', prompt)
            self.assertNotIn('data:image', prompt)

    def test_followup_and_no_symptoms_are_not_inferred(self):
        ref = self.save(self.survey(symptoms=('없음',), duration='3개월'),self.entry('흑색점'))
        exam.append_turn(ref['exam_id'],ref['version'],[],'그 부위는 팔입니다.','기록을 확인했습니다.')
        ctx = exam.evidence(exam.current(**args(ref)))
        self.assertEqual(ctx['findings'][0]['reported']['symptoms'],['없음'])
        self.assertEqual(ctx['recent_conversation'][0]['question'],'그 부위는 팔입니다.')
        facts = guidance.recorded_facts(ctx)
        self.assertIn('3개월',facts)
        self.assertIn('없음',facts)
        self.assertNotIn('가려움',facts)

    def test_multimodal_retake_and_late_generation(self):
        ref = self.survey(types=('skin','scalp'))
        ref = self.save(ref,self.entry('흑색점'))
        scalp = MODELS['hair-6class-performance-v1']
        ref = self.save(ref,self.entry(scalp['classes'][2],scalp['id']))
        old, token, _ = exam.claim_opinion(**args(ref))
        self.assertEqual(len(exam.evidence(old)['findings']),2)
        early = exam.begin_analysis(ref['exam_id'],'skin')
        late = exam.begin_analysis(ref['exam_id'],'skin')
        with self.assertRaises(exam.ExamConflict):
            exam.finish_analysis(ref['exam_id'],'skin',early,self.entry('흑색점'))
        ref2=exam.finish_analysis(ref['exam_id'],'skin',late,self.entry('광선각화증'))
        with self.assertRaises(exam.ExamConflict):
            exam.save_opinion(ref['exam_id'],ref['version'],token,{'status':'ready','text':'OLD'})
        with self.assertRaises(exam.ExamConflict):
            exam.append_turn(ref['exam_id'],ref['version'],[],'OLD','OLD')
        new = exam.report_snapshot(**args(ref2))
        self.assertEqual(new['entries'][0]['result']['top_class'],'광선각화증')
        self.assertEqual(new['entries'][1]['modality'],'scalp')
        self.assertEqual(new['opinion']['text'],'')

    def test_failed_retake_preserves_only_other_completed_modality(self):
        ref=self.survey(types=('skin', 'scalp'))
        ref=self.save(ref,self.entry('흑색점'))
        model=MODELS['hair-6class-performance-v1']
        ref=self.save(ref,self.entry(model['classes'][0],model['id']))
        token=exam.begin_analysis(ref['exam_id'],'skin')
        ref=exam.fail_analysis(ref['exam_id'],'skin',token)
        snapshot=exam.report_snapshot(**args(ref))
        self.assertEqual([item['modality'] for item in snapshot['entries']],['scalp'])
        self.assertFalse(exam.fail_analysis(ref['exam_id'],'skin',token))

    def test_owner_expiry_logout_and_delayed_end(self):
        ref = self.save(self.survey(),self.entry('흑색점'))
        owner=session['screening_owner']
        session['screening_owner']='different'
        with self.assertRaises(exam.ExamConflict):
            exam.current(**args(ref))
        session['screening_owner']=owner
        newref = self.survey()
        exam.end_exam(ref['exam_id'])
        self.assertEqual(exam.current(**args(newref))['entries'],{})
        exam.change_identity('next user')
        session['screening_owner']=owner
        with self.assertRaises(exam.ExamConflict):
            exam.current(**args(newref))

    def test_generation_once_even_if_concurrent_and_failure_is_explicit(self):
        ref = self.survey()
        _,token,op = exam.claim_opinion(**args(ref))
        self.assertIsNone(token)
        self.assertEqual(op['status'],'insufficient')
        ref = self.save(ref,self.entry('흑색점'))
        _,token,_ = exam.claim_opinion(**args(ref))
        self.assertIsNotNone(token)
        self.assertEqual(exam.claim_opinion(**args(ref))[-1]['status'],'pending')
        exam.save_opinion(ref['exam_id'],ref['version'],token,{'status':'failed','text':''})
        self.assertEqual(exam.claim_opinion(**args(ref))[-1]['status'],'failed')
        _,token,_ = exam.claim_opinion(**args(ref),retry=True)
        ready={'status':'ready','text':'SYNTHETIC OPINION'}
        exam.save_opinion(ref['exam_id'],ref['version'],token,ready)
        self.assertEqual(exam.claim_opinion(**args(ref))[-1],ready)
        self.assertEqual(exam.report_snapshot(**args(ref))['opinion'],ready)

    def test_bad_llm_claim_regenerated_and_outage_never_replaced(self):
        ref = self.save(self.survey(),self.entry('흑색점'))
        doc=exam.current(**args(ref))
        ctx=exam.evidence(doc)
        wrong=Mock(side_effect=[('이번 검사에서 광선각화증입니다.','local'), ('변화가 있는지 확인해 보세요.','local')])
        text,_=guidance.generate_verified(wrong,'내 결과는?',doc,ctx)
        self.assertIn('흑색점',text)
        self.assertNotIn('광선각화증',text)
        self.assertEqual(wrong.call_count,2)
        bad=Mock(return_value=('피부색 변화가 있습니다.','local'))
        with self.assertRaises(RuntimeError):
            guidance.generate_verified(bad,'내 결과는?',doc,ctx)
        outage=Mock(side_effect=RuntimeError('provider unavailable'))
        with self.assertRaises(RuntimeError):
            guidance.generate_verified(outage,'내 결과는?',doc,ctx)
        self.assertEqual(outage.call_count,1)

    def test_near_one_score_is_not_disease_probability_even_inside_advice(self):
        model=MODELS['skin-camera']
        label='흑색점'
        scores={key:(.999998 if key == label else .000002/9) for key in model['classes']}
        entry=exam.photo_entry('skin', {'model_id': model['id'], 'scores': scores, 'top_class': label},
                               self.img.getvalue(), 'upload')
        ref=self.save(self.survey(),entry)
        doc=exam.current(**args(ref))
        context=exam.evidence(doc)
        self.assertEqual(context['findings'][0]['observed']['model_score'], .999998)
        self.assertNotIn('100.0', guidance.prompt(context))
        valid='검사 부위의 변화를 기록하고 피부과에 상담하세요.'
        for invalid in ('100% 확률로 진단되므로 피부과 진료를 권합니다.',
                        '모델이 해당 질환을 100프로 정확하게 분류했으니 전문의에게 상담하세요.',
                        '거의 확실합니다. 따라서 99.9998％의 질환 보유 확률로 피부과 방문이 필요합니다.'):
            with self.subTest(invalid=invalid):
                mock=Mock(return_value=(invalid+' '+valid,'local'))
                reply,_=guidance.generate_verified(mock,'제 상태를 알려 주세요.',doc,context)
                self.assertIn(valid,reply)
                self.assertNotIn('확률',reply)
                self.assertNotRegex(reply,r'[%％]|프로|확실합니다')
                self.assertIn(label,reply)

    def test_skin_referral_and_reported_symptom_are_distinct_from_model_findings(self):
        ref = self.save(self.survey(), self.entry('흑색점'))
        doc = exam.current(**args(ref))
        ctx = exam.evidence(doc)
        ctx['findings'][0]['reported']['symptoms'] = ['가려움']
        actual = '피부 검사 결과는 흑색점과 가려움이 확인되었습니다. 안과 전문가와 상담하는 것을 추천드립니다.'
        valid = '변화가 있는지 기록하고 피부과에서 확인해 보세요.'
        text = guidance.supported_guidance(actual + ' ' + valid, ctx, '이번 검사 결과가 무엇인가요?')
        self.assertEqual(text, valid)

    def test_mismatched_label_and_eye_reset(self):
        with self.assertRaises(ValueError):
            exam.photo_entry('skin',{'model_id':'skin-v1','scores':{},'top_class':'흑색점'},self.img.getvalue(),'camera')
        ref=self.survey(types=('eye',))
        def eye(side,reset=False):
            ticket=exam.begin_analysis(ref['exam_id'],'eye')
            value={'modality':'eye','source':'camera','result':{side:{'disease':'일반','class':3,'confidence':92}},
                   'eye_images':{},'image':None}
            return exam.finish_analysis(ref['exam_id'],'eye',ticket,value,reset_eye_pair=reset)
        eye('left_eye',True)
        ref=eye('right_eye')
        self.assertEqual(set(exam.report_snapshot(**args(ref))['entries'][0]['result']),{'left_eye','right_eye'})
        ref=eye('right_eye',True)
        self.assertEqual(set(exam.report_snapshot(**args(ref))['entries'][0]['result']),{'right_eye'})


def args(ref):
    return {'exam_id':ref['exam_id'],'version':ref['version']}
