# MediFlow 종합 키오스크 통합 구상

> 기획 초안 / 미구현 항목 포함 · 2026-11-29 KST

팀원이 완성한 분류기·LLM·VLM을 같은 키오스크에서 사용할 수 있도록 두 검사 흐름을 제안한다. 기본 검사는 **안구, 두피, 피부(웹캠), 피부(현미경)** 네 부문에서 전문 분류기가 사진을 분류하고, 설명 LLM이 결과와 입력된 문진을 한국어로 풀어 준다. **VLM 확장 분석(연구용)**은 별도 메뉴에서 VLM이 이미지와 질문을 직접 처리한다. 담당 팀에 요청할 자료와 통과 기준은 [팀원 인계표](TEAM_MODEL_HANDOFF.md), [결정 사항과 구현 순서](OPEN_DECISIONS_AND_PHASES.md)에 정리했다.

## 현재 기준

| 기준 | 2026-11-29 확인 사항 |
| --- | --- |
| 공개 키오스크 코드 | `main`의 검사 설정은 안구·피부·두피 세 부문이다. 안구가 `ready`이고 피부와 두피는 `not_configured`다. UI 작업 브랜치와 장비의 운영 브랜치는 별도 근거로 기록한다. [공개 설정](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/config/screening_modalities.json) · [브랜치와 장비 대조](MODEL_AND_SECTOR_MAPPING.md#저장소와-관측-기준) |
| Jetson A(.10) | 운영 브랜치의 추적 커밋 위에 장비의 미커밋 변경이 있다. 읽기 전용 상태 API에서 안구·피부·두피가 모두 `ready`였다. 피부 6개, 두피 5개 가중치 파일과 분류기 실행 환경의 존재를 확인했다. 선택값은 웹캠 얼굴 PMG v2와 현미경 두피 양호 포함 6종이었다. 피부의 웹캠·현미경 모델은 한 피부 부문의 운영자 선택으로 제공된다. |
| 실제 동작의 증거 | 11월 28일 작업 기록에서 Jetson의 분류기 11개를 합성 이미지로 점검했고 관리자 모델 변경·저장, 피부·두피 업로드와 결과 표시를 확인했다. 11월 29일에는 상태 API와 파일만 관측했다. 실제 카메라 진단 성능과 네 부문 사용자 흐름의 검증은 후속 항목이다. |
| 텍스트 설명의 출발점 | 키오스크 연구 경로 E3는 완료된 안구 E0 결과의 JSON을 로컬 LLM에 전달하고 출처 결과를 참조한다. 장비의 채팅 상태는 `local/configured`였다. 학습 어댑터를 포함한 설명 LLM의 서빙과 사용자 결과 화면 연결은 별도 확인이 필요하다. [연구 프로토콜](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/docs/AI_EXPERIMENT_PROTOCOL.md) |
| 독립 영상 분석의 출발점 | 기존 MedGemma 연구 경로는 외안부 분석과 판단 보류를 다루며, 사진 추가학습 VLM의 저장 보고서는 네 부문의 닫힌 클래스 과제를 다룬다. 확장 메뉴의 지원 질환과 영상 형식은 결정 대상이다. [현 VLM 역할](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/config/vlm_analysis_role.txt) · [사진 VLM 평가](https://github.com/Phjrab/mediflow-medvlm/blob/018d673b2815c8f9b7cc44952a4b012109d11dbc/results/kiosk-heldout-20261128/README.md) |

기존 데이터셋 통합 가이드는 촬영 장비·부위에 따른 분류기 연결, 구조화 결과의 텍스트 설명, 이미지 기반 독립 VLM을 각각 설계했다. 이 초안은 그 구상을 네 부문의 사용자 흐름, 운영자 모델 선택, 저장 및 인계 계약으로 구체화한다. 기존 [실험 프로토콜](../AI_EXPERIMENT_PROTOCOL.md)은 연구 arm과 재현 절차에, [로컬 AI 운영 문서](../LOCAL_AI_RUNBOOK.md)는 서비스 운영과 제약에 적용한다. [데이터셋 통합 가이드](https://github.com/Phjrab/mediflow-datasets/blob/05fb39c8cb561da2d2eea5d9f1fe56a1ee969824/docs/research/integration/LLM_VLM_PROJECT_INTEGRATION_GUIDE_20261026.md)

## 화면과 데이터 흐름

~~~mermaid
flowchart LR
    Home["시작 화면"] --> Basic["기본 검사"]
    Home --> Research["VLM 확장 분석 · 연구용"]
    Basic --> Sector["부문 선택"]
    Sector --> Capture["권장 장비로 촬영 또는 업로드<br/>문진 입력"]
    Capture --> Quality["영상 품질·부위·장비 확인"]
    Quality -->|재촬영 필요| Capture
    Quality -->|입력 적합| Pick["호환 전문 분류기 선택"]
    Admin["운영자 모델 설정"] -.-> Pick
    Pick --> Classify["모델별 전처리와 분류"]
    Classify --> Record["원본 분류 결과 보존"]
    Record --> Summary["부문 결과와 세션 요약"]
    Record --> Explain["텍스트 LLM · 구조화 결과와 입력 문진"]
    Explain -->|설명 검증 통과| Summary
    Explain -->|설명 실패| Summary
    Research --> Ask["이미지·촬영 정보·질문·증상"]
    Ask -->|이미지 있음| VLM["독립 VLM과 전용 processor"]
    Ask -->|이미지 없음| Text["텍스트 질문 응답"]
    VLM --> Check["근거·출력·판단 보류 검증"]
    Text --> Check
    Check --> ResearchResult["연구 결과와 지원 범위 표시"]
~~~

| 화면 | 이용자가 하는 일과 보는 내용 |
| --- | --- |
| 시작과 기본 부문 선택 | 네 부문과 별도 연구 메뉴에서 목적을 고른다. 웹캠 피부는 얼굴 피부, 현미경 피부는 확대 병변 안내를 표시한다. 사용할 수 없는 부문에는 상태와 이유를 표시한다. |
| 촬영·문진 | 장비와 부위에 맞는 촬영 예와 입력 방식을 본다. 문진에는 직접 입력한 증상과 응답 없음이 구분된다. 품질 또는 촬영 조건이 맞지 않으면 다시 촬영하거나 해당 부문을 종료할 수 있다. |
| 기본 분류 결과 | 사용한 모델, 분류 항목, 모델 점수를 표시한다. 설명이 준비되면 원본 결과와 별도로 쉬운 한국어 설명, 확인 질문, 한계를 보여 준다. 설명이 실패해도 성공한 분류 결과와 다른 부문은 계속 열람할 수 있다. |
| 통합 요약 | 같은 세션의 부문별 결과, 판단 보류, 미실시, 실패를 표시한다. 각 결과의 근거와 후속 확인 항목을 열 수 있다. |
| 운영자 설정 | 각 부문의 모델 후보, 사용할 장비, 정상·양호 포함 여부, 검증 범위를 보여 준다. 첫 단계는 검증된 기본값과 운영자 수동 변경을 권고한다. 이용자 직접 선택은 별도 UX 결정이다. |
| VLM 확장 분석 입력·결과 | 질문, 직접 입력한 증상, 촬영 방식·부위·이미지를 받는다. 결과에 관찰, 후보, 추가 확인 질문, 근거와 한계, 지원 범위 밖 또는 판단 보류를 표시한다. 이미지가 없으면 텍스트 질문 응답으로 표시한다. |

기본 경로에서 LLM은 원본 분류 결과와 실제 문진을 참조한다. 결과 저장소가 모델 ID·라벨·점수를 권위 값으로 제공하고, 설명은 해당 결과 ID를 참조한다. 확장 모드의 영상 입력은 자체 processor와 지원 범위 검사를 거친다. 전문 분류 결과를 그 요청에 포함하는 결합 실험은 별도 연구 조건으로 다룬다. [입출력 계약 초안](INTEGRATION_CONTRACT_DRAFT.md)

약물과 치료 관련 구상은 질환 후보 탐색, 검토된 출처에 근거한 일반 정보, 의료진에게 확인할 항목을 제공하는 형태로 남긴다. 출처를 댈 수 없을 때는 근거 부족 상태를 표시한다. 개인별 약물 선택·용량·기간 결정은 의료진 검토 영역이다. 검토된 지식 자료 연결은 후속 선택지로 두고 출처와 버전을 평가한다. 기존 의료 VQA 어댑터와 사진 추가학습 어댑터의 확장 모드 적합성은 각각 확인한다. [Google MedGemma 모델 카드](https://developers.google.com/health-ai-developer-foundations/medgemma/model-card)
