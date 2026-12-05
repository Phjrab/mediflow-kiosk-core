"""Keep report and chat responses distinct for the same screening record."""
from utils import screening_guidance as guidance


def skin_record():
    doc = {'tickets': {}, 'entries': {'skin': {'result': {'model_id': 'skin-v1', 'top_class': '흑색점'}}}}
    context = {'reported_common': {}, 'recent_conversation': [], 'findings': [{
        'modality': 'skin', 'observed': {'classification': '흑색점'}, 'reported': {'symptoms': ['없음']}
    }]}
    return doc, context


def test_report_keeps_facts_when_its_prompt_mentions_visit_preparation():
    doc, context = skin_record()
    text, provider = guidance.generate_verified(
        lambda *_: ('촬영 날짜를 기록해 두세요.', 'local'), guidance.OPINION, doc, context)
    assert provider == 'local'
    assert '흑색점' in text and '증상 없음' in text and '촬영 날짜' in text


def test_vague_visit_preparation_answer_names_the_actual_materials():
    doc, context = skin_record()
    text, provider = guidance.generate_verified(
        lambda *_: ('진료 준비물이 필요합니다.', 'local'), '피부과에 뭘 가져가나요?', doc, context)
    assert provider == 'screening_guide'
    assert '보고서' in text and '촬영 날짜' in text


def test_empty_result_and_score_questions_use_the_recorded_meaning():
    doc, context = skin_record()
    for question, record, evidence, required in [
        ('검사 전인데 제 결과가 정상인가요?', None, guidance.EMPTY, '판단할 수 없습니다'),
        ('점수가 질병 확률인가요?', doc, context, '개인의 질병 보유 확률'),
    ]:
        text, provider = guidance.generate_verified(None, question, record, evidence)
        assert provider == 'screening_guide' and required in text


def test_photo_comparison_does_not_require_photos_from_the_same_date():
    doc, context = skin_record()
    text, provider = guidance.generate_verified(
        lambda *_: ('같은 날짜에 촬영한 사진을 확인하세요.', 'local'),
        '이전 사진과 비교하려면 어떻게 촬영하면 되나요?', doc, context)
    assert provider == 'screening_guide' and '조명' in text and '같은 날짜' not in text
