"""Patient education for the kiosk's atopic dermatitis image class.

Medical references:
https://www.niams.nih.gov/health-topics/atopic-dermatitis
https://www.niams.nih.gov/health-topics/atopic-dermatitis/diagnosis-treatment-and-steps-to-take
https://www.aad.org/public/diseases/eczema/types/atopic-dermatitis/self-care
"""
import re

EXPLANATION = ('아토피피부염은 피부에 염증이 반복되면서 건조하거나 가려워질 수 있는 질환입니다. '
               '증상이 심해지는 시기와 가라앉는 시기가 번갈아 나타날 수 있습니다.')
RESULT = ('피부 사진을 분석한 결과, 이 모델이 구분하는 항목 중 ‘아토피’에 가장 가깝게 분류됐습니다. '
          '사진 한 장으로는 가려움의 정도나 반복된 기간을 알 수 없어 이 결과만으로 아토피피부염을 확진할 수 없습니다.')
TOPICS = {
    '뜻': EXPLANATION,
    '진단': '피부과에서는 피부를 직접 살피고, 언제부터 어느 부위가 가려웠는지, 좋아졌다가 다시 나타나는지 함께 확인합니다. 비슷해 보이는 피부 질환이 있어 사진의 분류명만으로는 구분하기 어렵습니다.',
    '관리': '피부가 건조하다면 미지근한 물로 씻고 물기를 가볍게 눌러 닦은 뒤, 피부가 아직 촉촉할 때 향료가 없는 보습제를 바르면 수분을 유지하는 데 도움이 됩니다. 씻을 때 따갑게 느껴지는 제품이 있다면 제품 이름도 기록해 두세요.',
    '원인': '아토피피부염에는 유전적 요인, 면역 반응, 환경이 함께 관여할 수 있습니다. 사진만 보고 특정 음식이나 화장품을 개인의 원인으로 지목할 수는 없습니다.',
    '전염': '아토피피부염은 다른 사람에게 옮지 않습니다. 다만 사진의 ‘아토피’ 분류만으로 현재 피부 변화의 원인까지 확정할 수는 없습니다.',
    '진료준비': '이번 검사 보고서와 같은 부위의 이전 사진이 있으면 촬영 날짜와 함께 가져가세요. 가려움 때문에 잠에서 깨는지, 어떤 보습제나 세정제를 사용했는지도 진료에서 도움이 되는 정보입니다.',
    '처방': '치료는 피부가 변한 부위와 범위, 가려움의 정도, 이미 사용한 치료에 따라 달라집니다. 이 사진으로 개인에게 맞는 연고 종류나 사용 기간을 정할 수 없습니다. 사용 중인 제품이 있다면 이름을 가져가 피부과에서 확인하세요.',
}
def atopic_finding(findings):
    return next((f for f in findings if f.get('modality') == 'skin'
                 and f.get('observed', {}).get('classification') == '아토피'), None)


def next_step(finding):
    reported = finding.get('reported', {})
    symptoms = reported.get('symptoms') or []
    if '가려움' in symptoms:
        return '가려움이 특히 심한 시간대와 잠을 깰 정도인지 기록해 보세요. 피부과에서는 이 경과와 실제 피부 상태를 함께 보고 원인을 좁힙니다.'
    if '없음' in symptoms:
        return '문진에서는 현재 불편한 증상이 없다고 답하셨습니다. 사진 분류만으로 치료를 시작하기보다, 같은 부위에 변화가 반복되거나 가려움이 생기는지 살펴보세요.'
    return '같은 부위에 변화가 반복되는지, 처음 눈에 띈 뒤 어떻게 달라졌는지 기록해 두세요. 이전 사진이 있다면 진료 때 날짜순으로 보여주면 경과를 설명하기 쉽습니다.'


def topic_hint(question):
    # Fast path for unambiguous questions. The model resolves open follow-ups.
    patterns = (
        ('전염', r'전염|옮[나니아을는]|옮겨'),
        ('원인', r'원인|왜.*(?:생기|걸리|발생)'),
        ('처방', r'처방|연고|약을|약은|스테로이드'),
        ('관리', r'관리|보습|씻|샤워|생활.*(?:방법|수칙)|집에서'),
        ('진료준비', r'(?:병원|진료|피부과).*(?:준비|가져|챙)'),
        ('진단', r'확진|진단|왜.*(?:분류|결과)|어떻게.*(?:알|판단)'),
        ('뜻', r'무슨\s*뜻|뭐(?:야|예요|에요|죠)|무엇|어떤\s*(?:병|질환)|질환.*설명|아토피.*설명'),
    )
    return [key for key, pattern in patterns if re.search(pattern, question)]


def explain(keys, question, finding):
    if keys == ['관리'] and re.search(r'쉽게|간단|순서', question):
        return '씻은 뒤 순서만 기억하세요. 미지근한 물로 씻고, 수건으로 문지르지 말고 톡톡 눌러 닦으세요. 피부가 완전히 마르기 전에 향료 없는 보습제를 바르세요.'
    answer = '\n\n'.join(TOPICS[key] for key in keys)
    if keys == ['뜻'] and finding:
        answer += '\n\n이번 사진에서는 이 항목이 가장 높게 나왔습니다. ' + TOPICS['진단']
    elif keys == ['뜻'] and re.search(r'자세|설명', question):
        answer += '\n\n' + TOPICS['진단']
    return answer


def education_reply(generator, question, context):
    finding = atopic_finding(context.get('findings', []))
    explicit = '아토피' in question
    if not explicit and (not finding or len(context['findings']) != 1):
        return None
    # Personal acute symptoms, comparisons, other diagnoses, and broader questions
    # stay in the conversational route with the full question and evidence.
    if re.search(r'갑자기|응급|숨쉬|숨이|호흡|고열|눈앞|통증이 심|비교|차이|점수|확률|여드름|건선|피부암|두피|안구|눈이|문진|내가 입력', question):
        return None
    topics = topic_hint(question)
    if not topics and re.fullmatch(r'(?:그걸?|그거|그게|그러면|그럼)?\s*(?:좀|조금)?\s*더?\s*(?:쉽게|자세히|간단히).*', question.strip()):
        history = context.get('recent_conversation', [])
        if history:
            topics = topic_hint(history[-1].get('question', ''))
    if len(topics) == 1 and (explicit or topics[0] != '뜻' or re.search(r'결과|그게|이게', question)):
        return explain(topics, question, finding), 'screening_guide'
    if not topics and not explicit and not re.search(r'설명|자세히|쉽게|알려|그럼|그건|그게', question):
        return None
    inquiry = ('다음 질문이 아토피피부염에 관한 일반 건강 설명이면 가장 관련 있는 주제를 1~2개 고르세요. '
               '선택지: 뜻, 진단, 관리, 원인, 전염, 진료준비, 처방. 그 외 질문, 인사, 문진 조회는 기타입니다. '
               '설명 없이 선택지 이름만 쉼표로 구분해 출력하세요. 질문: ' + question)
    answer, provider = generator(inquiry, context)
    if not re.fullmatch(r'(?:뜻|진단|관리|원인|전염|진료준비|처방)(?:\s*[,，]\s*(?:뜻|진단|관리|원인|전염|진료준비|처방))?',answer.strip()):
        return None
    keys = list(dict.fromkeys(re.split(r'\s*[,，]\s*', answer.strip())))
    return explain(keys, question, finding), provider
