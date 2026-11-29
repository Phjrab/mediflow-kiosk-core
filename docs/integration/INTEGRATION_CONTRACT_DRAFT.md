# 통합 입출력과 실패 처리 계약

> 기획 초안 / 미구현 항목 포함 · 2026-11-29 KST

이 문서의 필드와 예시는 검토용이다. 현재 API와 저장 레코드의 진화 방향을 제안하며 엔드포인트, 테이블, 파일 형식은 구현 단계에서 확정한다. 예시의 식별자와 점수는 합성 값이다.

## 기존 코드와 제안 계약의 연결

| 기존 계약 | 가져올 부분 | 구현을 검토할 부분 |
| --- | --- | --- |
| 공개 키오스크의 `/api/screening/config`와 .10의 모델 선택·분류 응답 | 장비 역할, 준비 상태, 모델 ID와 점수의 출발점. .10은 피부·두피에서 사용자 흐름에 적용됐다. | 네 부문 식별자, 모델 버전, 촬영 규약, 세션·결과 ID 및 영속 저장을 계약에 추가한다. [공개 부문 설정](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/config/screening_modalities.json) · [장비 관측](MODEL_AND_SECTOR_MAPPING.md#장비-10-관측) |
| E3 설명 경로 | 같은 표본의 성공한 E0 결과를 읽고 구조화된 텍스트 입력으로 바꾼다. 출처 결과 digest와 생성 설정을 남기는 방식을 재사용할 수 있다. | E0 전용 연구 레코드를 공통 부문 결과에 연결하고, 사용자가 입력한 문진과 결과 참조를 검증한다. [E3 코드](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/experiments/explanation.py) |
| `/v1/analyze-eye`의 외안부 VLM | 이미지 검증, `vision_ingested`, `analysis_status`, `image_quality`, `abstain`, `unsupported_input`, 버전과 provenance 검증을 참고한다. | 기존 입력은 외안부 ROI와 고정 5클래스다. 확장 요청은 질문, 기기·부위, 지원 스코프, 후보·출처·검토 상태를 별도로 형식화한다. [VLM 클라이언트](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/utils/vlm_client.py) · [외안부 역할](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/config/vlm_analysis_role.txt) |
| 데이터셋 가이드의 설명 입력 | 클래스 순서와 한국어 설명 입력의 근거를 보존한다. 기존 학습 렌더러는 필요한 구조화 결과를 `context`에서 읽는 방안을 제시한다. | 서비스 전용 공통 envelope를 작업 입력 타입으로 매핑하고, 레지스트리·검증기로 같은 클래스 버전을 사용한다. [설명 입력·출력 가이드](https://github.com/Phjrab/mediflow-datasets/blob/05fb39c8cb561da2d2eea5d9f1fe56a1ee969824/docs/research/integration/LLM_VLM_PROJECT_INTEGRATION_GUIDE_20261026.md#3-첫-llm-실험) |

## 공통 필드와 저장 책임

| 레코드 | 최소 필드 |
| --- | --- |
| 요청 | `schema_version`, `mode`, `session_id`, `request_id`, `sector_id`, 사용자 부문명, 내부 `domain_id`, `task_id`, 촬영 장치·부위·배율·입력 규약, `image_id` 또는 텍스트 전용 입력, 문진 응답 상태, 요청 모델과 정책. |
| 원본 분류 결과 | `result_id`, `request_id`, `image_id`, 입력 품질과 지원 범위, 요청 모델과 실제 실행 모델, 후보·버전·해시, base revision 및 adapter/processor가 적용되는 경우 해당 식별자·버전·해시. 전처리 규약과 클래스 배열의 버전·해시, 인덱스 순서대로 정렬된 원본 점수, score 의미, 보정 상태, 정책과 선택 이유. 값 변경 이력은 새 결과로 추가한다. |
| 설명 | `explanation_id`, `source_result_id`, 원본 digest, 문진 snapshot 참조, 설명 생성 모델·adapter·tokenizer·템플릿 버전과 해시, 입력 검증과 생성 상태, 한국어 설명, 확인 질문, 한계. 원본 모델 ID·라벨·수치 표시는 원본 레코드에서 렌더링한다. |
| 확장 VLM 결과 | `result_id`, 요청과 입력 참조, 실제 모델·adapter·processor provenance, 이미지 입력 확인, 영상 품질, 판정 상태, 관찰, 후보, 출처, 한계, 검토 상태. 출처의 식별자·버전·근거 위치와 검토 상태를 저장한다. |

공통 식별자는 세션 안에서 해석한다. 같은 `request_id`와 동일한 입력으로 재시도하면 성공 레코드를 재사용한다. 같은 ID의 입력이 다르면 충돌 상태를 돌려준다. 모델 변경 뒤에는 새 요청으로 기록한다. 원본 분류 결과를 먼저 저장하고 설명은 별도 레코드로 추가하므로 설명 장애 중에도 분류 결과를 확인할 수 있다. 결과와 문진은 필요한 범위만 접근 가능하게 하고 공개 문서에는 이미지 ID와 집계 또는 합성 예시를 사용한다.

점수의 표시는 `uncalibrated_model_score`와 같은 의미를 라벨 옆에 드러낸다. 보정 검증을 마친 경우에만 보정 방법과 적용 데이터 버전을 기록한다. 생성 모델이 자체 보고한 신뢰도는 질환 확률로 표시하지 않는다. 입력 누락은 `missing`, 이용자가 명시적으로 증상이 없다고 답한 경우는 `reported_none`으로 구분한다.

## 예시 A 기본 검사

~~~json
{
  "schema_version": "draft-0.1",
  "mode": "classifier_then_llm",
  "session_id": "demo-session",
  "request_id": "demo-basic-01",
  "sector": {"id": "scalp", "label": "두피", "domain_id": "hair", "task_id": "scalp6"},
  "image_id": "demo-image-01",
  "capture": {"device": "usb_microscope", "region": "scalp", "magnification": null},
  "survey": {"itching": {"status": "missing", "value": null}},
  "selection": {"policy": "manual_default", "requested_model_id": "hair-6class-performance-v1"}
}
~~~

~~~json
{
  "schema_version": "draft-0.1",
  "mode": "classifier_then_llm",
  "session_id": "demo-session",
  "request_id": "demo-basic-01",
  "image_id": "demo-image-01",
  "classification": {
    "result_id": "demo-result-01",
    "status": "assessed",
    "input_quality": {"status": "accepted", "issues": []},
    "selection": {
      "policy": "manual_default",
      "requested_model_id": "hair-6class-performance-v1",
      "executed_model_id": "hair-6class-performance-v1",
      "reason": "approved_for_task_and_device"
    },
    "artifact": {"version": "v1", "sha256": "<model-sha256>", "adapter": null, "processor": null},
    "preprocessing": {"version": "<preprocess-version>", "sha256": "<preprocess-sha256>"},
    "classset": {
      "version": "scalp6-v1",
      "sha256": "<classset-sha256>",
      "labels": ["모낭사이홍반", "미세각질", "비듬", "탈모", "피지과다", "양호"]
    },
    "scores": [0.10, 0.22, 0.46, 0.10, 0.08, 0.04],
    "top_index": 2,
    "score_meaning": "uncalibrated_model_score",
    "calibration_status": "unverified"
  },
  "explanation": {
    "explanation_id": "demo-explanation-01",
    "source_result_id": "demo-result-01",
    "source_result_digest": "<source-result-sha256>",
    "status": "timeout",
    "generator": {"model_id": "<candidate>", "base_revision": "<revision>", "adapter_sha256": "<adapter-sha256>", "prompt_version": "ko-explainer-draft"},
    "content": null
  }
}
~~~

## 예시 B VLM 확장 분석

~~~json
{
  "schema_version": "draft-0.1",
  "mode": "vlm_research",
  "session_id": "demo-session",
  "request_id": "demo-research-01",
  "sector": {"id": null, "label": "VLM 확장 분석", "domain_id": "research", "task_id": "image_question"},
  "image_id": "demo-image-02",
  "capture": {"device": "camera", "region": "declared_by_user", "conditions": null},
  "question": "이 사진에서 설명할 수 있는 특징은 무엇인가요?",
  "survey": {},
  "selection": {"requested_model_id": "<research-candidate>", "policy": "approved_research_candidate"}
}
~~~

~~~json
{
  "schema_version": "draft-0.1",
  "mode": "vlm_research",
  "session_id": "demo-session",
  "request_id": "demo-research-01",
  "image_id": "demo-image-02",
  "result_id": "demo-vlm-result-01",
  "status": "abstain",
  "image_ingested": true,
  "input_quality": {"status": "insufficient", "issues": ["blur"]},
  "artifact": {"model_id": "<research-candidate>", "base_revision": "<revision>", "adapter_sha256": "<adapter-sha256>", "processor_version": "<version>", "processor_sha256": "<processor-sha256>"},
  "observations": [],
  "candidates": [],
  "follow_up_questions": ["같은 부위를 선명하게 다시 촬영할 수 있나요?"],
  "evidence": [],
  "limitations": ["사진 흐림으로 관찰 보류"],
  "treatment_information": {"status": "not_requested", "sources": []},
  "review_status": "unreviewed"
}
~~~

이미지가 없으면 `task_id=text_question`, `image_id=null`, `image_ingested=false`로 표시한다. 영상과 무관한 일반 설명에는 시각 관찰 필드를 비운다. 이미지 기반 요청은 분류기 예측과 평가용 기준 라벨을 받지 않는다. 치료 정보 요청에서 검토된 출처가 부족하면 `treatment_information.status=evidence_unavailable`로 남긴다.

## 실패 상태와 사용자 화면

| 상태 | 저장·화면 처리 |
| --- | --- |
| `invalid_input` | 필수 입력 또는 이미지 품질 문제를 표시하고 입력 수정이나 재촬영을 안내한다. |
| `unsupported_input` | 모델 계약 밖의 부위·촬영 방식·질문임을 표시한다. 다른 과제의 출력으로 바꾸지 않는다. |
| `model_unavailable` | 요청한 후보와 원인을 남긴다. 운영자 확인 또는 재시도를 안내하고, 다른 모델을 쓸 때는 명시적으로 새 요청을 시작한다. |
| `abstain` | 모델이 판단을 보류한 사유를 표시한다. 정상 라벨은 모델의 클래스에 있으며 유효한 예측인 경우에만 표시한다. |
| `timeout` | 실패 단계와 재시도를 표시한다. 설명 단계의 timeout이면 분류 결과는 표시하고 설명 카드에 별도 상태를 표시한다. |
| `invalid_output` | 스키마 오류, 원본 값 불일치 또는 검토되지 않은 근거를 기록하고 해당 설명이나 확장 결과의 표시를 보류한다. |
| `not_performed` | 해당 부문을 시행하지 않았음을 표시한다. 입력 누락과 모델의 판단 보류는 각각의 상태를 표시한다. |
