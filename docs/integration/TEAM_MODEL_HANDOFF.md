# 팀원 모델 인계와 통합 준비

> 기획 초안 / 미구현 항목 포함 · 2026-11-29 KST

연구 저장소의 파일과 기록, 재현 가능한 체크포인트 전달, 제품 장비에서의 사용 가능 여부를 각각 확인한다. 담당자는 역할 기준으로 기입했고 개인 배정은 미정이다.

| 역할과 후보 | 확보한 자료 | 인계 상태와 남은 확인 | 담당 역할 |
| --- | --- | --- | --- |
| 전문 분류기 · 안구 | 공개 키오스크의 외안부 EfficientNet-B0 상태 딕셔너리와 클래스 매핑, 운영 안구 경로. | **제공 완료** · 공개 파일과 계약 근거. **미확인** · 향후 운영 기준 가중치·ROI·환경 manifest 동결, 목표 장비 평가와 재현 담당. [모델 무결성 목록](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/models/SHA256SUMS) | 안구 분류기 담당 · 미정 |
| 전문 분류기 · 두피, 웹캠 얼굴, 현미경 피부 | 공개 후보와 촬영 적응 패키지의 클래스·전처리·해시, .10의 파일과 합성 사진 기능 확인 기록. | **제공 완료** · 공개 선정을 위한 metadata 및 .10 배치. **미확인** · 네 부문용 추천 후보와 실제 촬영 조건별 검증, 가중치 재배포 절차. [공식 색인](https://github.com/Phjrab/mediflow-datasets/blob/d52bd95e4b6417ad39aa4550eaaf257dd40d29ed/results/CANDIDATE_INDEX.json) · [장비 관측](MODEL_AND_SECTOR_MAPPING.md#장비-10-관측) | 데이터셋·분류기 담당 · 미정 |
| 설명용 의료 텍스트 LLM | V6 텍스트 6조건 및 Qwen 의료 텍스트 학습 카드. 로컬 범용 Qwen2.5 채팅과 E3는 연결 비교 기준이다. | **제공 예정** · 선정 후보의 실제 adapter, 접근 방법 및 파일 해시, 설명 프롬프트와 base 대비 설명 평가 전달. **미확인** · 목표 서빙에 adapter를 적용한 같은 모델인지와 제품 UI 연결. [실행 카드](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/ADAPTER_CARDS.md) | 텍스트 LLM 담당 · 미정 |
| 의료 VQA VLM | V6 VQA 4조건 기록. 사진 학습이 이어받은 이전 Qwen3.5-2B 의료 VQA 어댑터의 의료 VQA 실행 카드와 재로드 기록. | **제공 예정** · 실제 파일·권한과 검증된 재로드, 템플릿·processor, 지원 영상과 질문 범위 근거. **미확인** · 확장 분석 후보 선정과 독립 평가. [첫 시드 기록](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/recorded_first_seed_status_20261116.json) | 의료 VQA 담당 · 미정 |
| 사진 추가학습 VLM | Qwen3.5-2B의 의료 VQA 시작점과 783 step 학습, 최종 저장·새 GPU 프로세스 재로드 및 312장 보고서. | **제공 완료** · 공개 집계와 학습 계보. **제공 예정** · 접근 가능한 최종 어댑터와 SHA-256, 배포 manifest. **미확인** · 목표 장비 서빙, 범용 이미지·약물 질문 능력. [사진 학습·평가 보고서](https://github.com/Phjrab/mediflow-medvlm/blob/018d673b2815c8f9b7cc44952a4b012109d11dbc/results/kiosk-heldout-20261128/report-ko/README.md) | 사진 VLM 담당 · 미정 |
| 키오스크·평가 | 운영자 모델 제어, 분류 UI, .10의 공개 상태 API와 기존 연구 프로토콜. | **제공 예정** · 네 부문 흐름과 설명·확장 계약의 검토, 실제 장비 시나리오, 부문별 독립 평가 및 실패 처리 확인. | 키오스크·평가 담당 · 미정 |

전문 분류기 담당, 의료 모델 담당, 키오스크 담당, 평가 담당의 개인 배정은 모두 미정이다. 분류기 담당은 입력·클래스·가중치, 의료 모델 담당은 base·adapter와 생성 계약, 키오스크 담당은 선택과 사용자 화면, 평가 담당은 고정 검증과 결과 해석을 맡는 안을 제안한다.

## 의료 텍스트·VQA·사진 자산 대조

V6의 11월 16일 기록은 Qwen3-1.7B, Qwen3-4B, Gemma 3 4B, MedGemma 1.5 4B, Phi-4-mini, SmolLM3-3B의 텍스트 조건 6개와 Qwen3.5-2B, Gemma 3 4B, MedGemma 1.5 4B, SmolVLM2-2.2B의 VQA 조건 4개에서 학습·최종 저장·새 프로세스 재로드를 확인했다. 그 기록은 독립 품질 평가를 미완료로 표시한다. 11월 17일 기록은 생성 길이 보정, 11월 24일 기록은 상한 프로토콜 고정이다. 11월 28일 완료 제어 코드는 실행 관리의 근거다. 최종 설명 모델 선정과 제품 설명 평가의 완료 근거는 확인되지 않았다. [첫 시드 결과](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/recorded_first_seed_status_20261116.json) · [길이 보정](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/recorded_initial_calibration_20261117.json) · [고정 기록](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/recorded_cap_freeze_20261124.json)

| 비교 자산 | 확인된 식별 정보 | 사용 전 확인 |
| --- | --- | --- |
| 기존 텍스트 학습 실행 예시 | `Qwen/Qwen3-1.7B` base `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`, 카드의 step 525 adapter digest `0a1d2fbcf96b01b9fd84c6b4377930e0f042ba5f6b4f0432bdef9a932e83a0d9`. `Qwen/Qwen3-4B`도 카드에 base revision과 adapter digest가 있다. 두 카드는 의료 텍스트 학습 이력의 예시다. | V6 조건과 과거 step 525 기록은 각각 run manifest로 추적한다. 한국어 설명과 원본 충실성, 알고 있는 증상과 모르는 증상의 구분을 별도 검증한다. Transformers 재로드 기록과 .11의 GGUF 서빙은 서로 다른 조건이다. 목표 엔진에서 adapter 적용 또는 변환 전후 일치를 확인한다. [모델 준비 메타데이터](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/model_preparation.json) · [실행 카드](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/ADAPTER_CARDS.md) |
| 이전 의료 VQA와 사진 SFT | 사진 SFT base `Qwen/Qwen3.5-2B` revision `15852e8c16360a2fea060d615a32b45270f8a8fc`. 기존 SLAKE 의료 VQA 실행의 step 100 adapter에서 이어 시작했다. | 초기 adapter와 사진 SFT 최종 adapter를 별도 체크포인트로 전달한다. 기반 모델의 지원 범위, 학습 어댑터가 최적화한 과제, 실제 검증 범위를 각각 기록한다. [사진 VLM 계보](https://github.com/Phjrab/mediflow-medvlm/blob/018d673b2815c8f9b7cc44952a4b012109d11dbc/results/kiosk-heldout-20261128/report-ko/README.md) |
| 현재 운영 연결의 비교 기준 | .10의 로컬 채팅 설정과 기존 Qwen2.5-3B 연결 기록. 일반 범용 LLM 경로를 비교 대조군으로 사용할 수 있다. | 같은 기본 모델을 직접 쓴 경우와 특정 학습 adapter가 적용된 모델을 served ID, base revision, artifact hash 및 적재 기록으로 표시한다. [로컬 AI 운영 문서](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/docs/LOCAL_AI_RUNBOOK.md) |

형식과 한국어 지시문은 별도 검증이 필요하다. 이전 V5의 고정 validation 일부에서는 원문과 한국어 번역의 엄격한 응답 형식이 다르게 관측됐다. 이 결과는 소규모 진단이며 제품 설명 능력의 판정 기준으로 사용하지 않는다. [형식 진단](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v5/RESULTS_KO.md)

## 후보마다 인계할 항목

| 묶음 | 팀이 채울 항목 | 확인할 증거 |
| --- | --- | --- |
| 모델 정체성·배송 | 역할, 후보명, 제안 sector/domain/task, base ID와 정확한 revision, adapter/checkpoint·processor·tokenizer·프롬프트 버전, 각 파일 SHA-256, 권한·만료·저장 위치·라이선스 | 별도 접근 권한으로 manifest와 실제 파일 대조, 가중치·원본 사진의 승인된 전달 경로 |
| I/O와 오류 | 클래스 순서·정의, 정상 포함 여부, 지원 부위·장비·배율, 입력 크기·색 공간·정규화·resize/crop, 출력 결합·파서, 보류 및 범위 밖 동작, 비민감 예제 한 건 | 동일 예제의 전처리·출력 계약과 클래스 순서 일치 |
| 학습·평가 | 데이터 버전·split/freeze, 그룹 독립성 및 중복 검토, 코드 SHA, 학습 설정, validation 선정 이유, 독립 test 집계와 한계, 결과 설명의 한국어 검토 | 원본 보고서와 집계 표, 기준 라벨 출처, 미평가 항목 표시 |
| 재로드·제품 환경 | 최종 저장 및 fresh reload 증거, 런타임·버전, 양자화·가속기, 목표 장비에서 메모리·cold/warm 지연·오류·타임아웃 | 선택한 엔진에서 실제 artifact가 로드됐음을 확인하는 기록과 사용 조건 |
| 담당과 진행 | 담당자, 제공 예정·제공 완료·미확인, 자료 확인일, 후속 변경 시 연락 경로 | 단계별 인계 확인 및 남은 항목 목록 |

GitHub에는 manifest, 계약 예시, 코드 참조와 집계를 올린다. 실제 파일의 전달과 접근 승인 기록은 팀이 지정한 저장 경로에서 관리한다. 공개 링크의 존재는 수신자의 파일 접근을 증명하지 않으므로 인계 때 확인한다.
