from utils import screening_guidance as guide


def example(symptoms):
    finding = {'modality':'skin', 'observed':{'classification':'아토피'},
               'reported':{'body_site':'팔 안쪽', 'duration':'2주', 'symptoms':symptoms}}
    return {'findings':[finding], 'recent_conversation':[], 'reported_common':{}}


def test_report_separates_reported_symptoms_from_general_information():
    for symptoms, expected in [(['가려움'],'심한 시간대'), (['없음'],'불편한 증상이 없다고')]:
        text, provider = guide.generate_verified(lambda *_: ('진단', 'local'), guide.OPINION, {}, example(symptoms))
        assert provider == 'local'
        assert all(word in text for word in ('팔 안쪽', '2주', '확진할 수 없', '염증', expected))


def test_follow_up_explains_earlier_topic_in_simpler_words():
    context = example(['가려움'])
    previous, _ = guide.generate_verified(None, '집에서 어떻게 관리해야 하나요?', {}, context)
    context['recent_conversation'] = [{'question':'어떻게 관리해야 하나요?', 'answer':previous}]
    answer, _ = guide.generate_verified(None, '그걸 좀 더 쉽게 설명해 줄래?', {}, context)
    assert answer != previous and '톡톡' in answer and '보습제' in answer


def test_general_question_without_an_exam_does_not_assign_a_result():
    answer, _ = guide.generate_verified(None, '아토피가 무슨 뜻인가요?', None, guide.EMPTY)
    assert '염증' in answer and '이번 사진' not in answer


def test_other_disease_does_not_inherit_atopic_education():
    from utils.atopic_education import education_reply
    assert education_reply(None, '여드름은 전염되나요?', example(['가려움'])) is None
