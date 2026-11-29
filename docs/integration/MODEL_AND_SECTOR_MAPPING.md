# 검사 부문과 모델 대응

> 기획 초안 / 미구현 항목 포함 · 2026-11-29 KST

## 저장소와 관측 기준

2026-11-29에 GitHub 브랜치와 키오스크 장비를 대조했다. 현재 작업 사본의 `origin`은 `Phjrab/mediflow-kiosk-core`다. 기존 사본과 .10은 같은 운영 브랜치와 추적 커밋을 가리키고, 각각 미커밋 변경이 있었다. 검토 브랜치는 공개 `main`을 기준으로 한다. 아래 날짜는 커밋 날짜 또는 기록의 관측 날짜다.

| 저장소 · 브랜치 | 전체 SHA | 기록과 관측일 |
| --- | --- | --- |
| mediflow-kiosk-core · `main` | `bfab34c79381d1603a5ada1e8a96bee7babcc284` | 2026-09-29 커밋. 공개 세 부문 설정과 E0–E4 연구 계약 읽기. [검사 설정](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/config/screening_modalities.json) · [실험 프로토콜](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/docs/AI_EXPERIMENT_PROTOCOL.md) |
| mediflow-kiosk-core · `codex/ui-mediflow-guided-screening` | `3d5798db9854f1fc50aafbba07929f9e5f76d6e3` | 2026-10-07 커밋. 안내형 검사 선택 UI와 세 부문 설정을 확인했다. [검사 선택 UI](https://github.com/Phjrab/mediflow-kiosk-core/blob/3d5798db9854f1fc50aafbba07929f9e5f76d6e3/web/templates/screening_select.html) |
| mediflow-kiosk-core · `codex/admin-control-a-deploy` | `4b87d9e6a1a763a4117499f6cea34fb3453ae1c3` | 2026-10-07 커밋. .10 추적 기준. 다음 절의 장비 변경과 별도로 해석한다. [운영 기준](https://github.com/Phjrab/mediflow-kiosk-core/blob/4b87d9e6a1a763a4117499f6cea34fb3453ae1c3/docs/agent/admin-control/BASELINE.md) |
| mediflow-datasets · `main` | `05fb39c8cb561da2d2eea5d9f1fe56a1ee969824` | 2026-11-29 커밋. 이전 `d52bd95e4b6417ad39aa4550eaaf257dd40d29ed` 이후 변경은 보고서 인계·문서와 ignore 항목이다. .10의 모델 카탈로그는 이전 커밋을 가리킨다. [변경 비교](https://github.com/Phjrab/mediflow-datasets/compare/d52bd95e4b6417ad39aa4550eaaf257dd40d29ed...05fb39c8cb561da2d2eea5d9f1fe56a1ee969824) |
| mediflow-medvlm · `main` | `87df64d03acb79eb86f432456141aa9a518239b5` | 2026-08-13 커밋. 아래 작업 브랜치의 연구 기록은 각 브랜치에서 확인했다. [기본 브랜치 README](https://github.com/Phjrab/mediflow-medvlm/blob/87df64d03acb79eb86f432456141aa9a518239b5/README.md) |
| mediflow-medvlm · `codex/kiosk-terminal-workflow-20261126` | `b859d19b95e0c49d6738a5fe4dd7fe0d2884949a` | 2026-11-27 커밋. 사진 데이터 준비·학습·재로드 스크립트와 문서 존재. [로컬 사진 실행 문서](https://github.com/Phjrab/mediflow-medvlm/blob/b859d19b95e0c49d6738a5fe4dd7fe0d2884949a/docs/research/LOCAL_PHOTO_START_KO.md) |
| mediflow-medvlm · `codex/kiosk-heldout-results-20261128` | `018d673b2815c8f9b7cc44952a4b012109d11dbc` | 2026-11-28 평가. 11월 29일 보고서 커밋에 학습·저장·새 프로세스 재로드와 홀드아웃 집계가 있다. [상세 보고서](https://github.com/Phjrab/mediflow-medvlm/blob/018d673b2815c8f9b7cc44952a4b012109d11dbc/results/kiosk-heldout-20261128/report-ko/README.md) |
| mediflow-medvlm · `codex/v6-continuous-supervisor-20261128` | `b86006d83d0d82cb3f69c7c8443a2e4efc760731` | 2026-11-16 첫 시드 학습·저장·새 프로세스 재로드 기록과 11월 24일 생성 길이 상한 고정 기록을 확인했다. 11월 28일 제어 코드가 존재한다. [첫 시드 기록](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/recorded_first_seed_status_20261116.json) · [상한 고정](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/reports/public_summary/v6/recorded_cap_freeze_20261124.json) · [완료 제어 코드](https://github.com/Phjrab/mediflow-medvlm/blob/b86006d83d0d82cb3f69c7c8443a2e4efc760731/src/mediflow_medvlm/campaign_v6_completion.py) |

### 장비 .10 관측

- **파일·코드 존재, 11월 29일.** 공개 운영 SHA 위의 장비 카탈로그 `config/photo_models.json`과 `utils/photo_models.py`, `utils/photo_inference.py`, `utils/photo_screening.py` 및 화면 변경을 확인했다. 선택지의 이름과 크기에 맞는 가중치 파일은 피부 6개와 두피 5개였다. 기기 내 파이썬 실행 파일도 존재했다. 이 파일들은 장비의 미커밋 상태라 공개 커밋 링크가 없다.
- **설치와 UI 동작, 11월 28일 작업 기록.** 11개 모델의 원본 해시와 합성 사진 추론, 관리자 설정 저장, 피부·두피 업로드 결과 화면을 확인했다. 카메라로 실제 촬영한 질환 사진의 독립 평가는 이 기록의 검증 범위 밖이다.
- **실행 상태, 11월 29일.** `GET /api/screening/config` HTTP 200에서 `eye`, `skin`, `scalp`가 모두 `ready`였다. 선택값은 `web_skin-v2`와 `hair-6class-performance-v1`이었다. `GET /api/chat/status`는 `local/configured`, 보고서 브리지 상태는 HTTP 200이었다. .11 모델의 현재 정체나 학습 어댑터 적용 여부는 이 조회에서 확인할 수 없다.
- **일반 로컬 LLM의 이전 기록.** 11월 26일 작업에서 .11의 Qwen2.5-3B-Instruct Q4_K_M로 채팅 응답을 점검했다. 이는 운영 채팅의 연결 참고 기록이다. 의료 설명용 학습 어댑터의 서빙 정합성과 배포 여부는 여전히 확인 항목이다. [로컬 AI 서빙 계약](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/docs/LOCAL_AI_RUNBOOK.md)

## 기본 검사 부문

아래 ID는 제안이며 기존 운영 ID와 모델 색인은 현재 기준을 유지한다.

| 화면 부문 | 기존 domain / 제안 sector · task | 입력과 후보 | 클래스와 확인 범위 |
| --- | --- | --- | --- |
| 안구 | kiosk `eye`, 사진 VLM `eye` / `eye` · `external_eye5` | 일반 카메라 외안부에서 적절한 단안 ROI 추출. 기존 EfficientNet-B0, RGB 224×224. 안저는 지원 범위에서 제외한다. | 결막염·다래끼·백내장·일반·포도막염 순서. 기존 UI와 연구 경로가 있고 사진 VLM 홀드아웃에는 독립 기준 라벨이 없다. [공개 안구 클래스](https://github.com/Phjrab/mediflow-kiosk-core/blob/bfab34c79381d1603a5ada1e8a96bee7babcc284/config/screening_modalities.json) |
| 두피 | datasets `hair`, 사진 VLM `scalp` / `scalp` · `scalp5` 또는 `scalp6` | USB 현미경 확대 두피. 공개 5종 v1·v2, 촬영 적응 5종, 공개 6종 성능 우선 B1 384와 경량 B0 256. | 모낭사이홍반·미세각질·비듬·탈모·피지과다. 6종에서만 뒤에 양호를 추가한다. 홀드아웃에는 양호 기준 사진이 없다. |
| 피부(웹캠) | datasets `web_skin`, 사진 VLM `face` / `skin_webcam` · `face_skin5` | 웹캠 정면 얼굴 피부. 공개 B0 v1·PMG v2, 웹캠 적응 PMG. 스마트폰 얼굴 후보는 별도 입력 규약이며 포함 여부는 미정이다. | 건선·아토피·여드름·정상·주사. 얼굴 자료 범위에서 평가되었다. 전신 피부나 장비 일반화는 별도 근거가 필요하다. |
| 피부(현미경) | datasets `skin`, 사진 VLM `skin` / `skin_microscope` · `microscope_lesion10` | USB 현미경 확대 피부 병변. 공개 EfficientNet-B0 224와 촬영 적응 B0 224. 확대 조건과 입력 부위를 확인한다. | 광선각화증·기저세포암·보웬병·사마귀·지루각화증·편평세포암·표피낭종·피부섬유종·혈관종·흑색점. 정상 클래스 없음. 원본 평가의 병변 근접 사진 성능과 실제 현미경 성능을 별도로 기록한다. |

Keras 모델의 RGB 0–255 입력, 모델 내부 재스케일, 후보별 입력 크기와 resize·crop 규약을 지킨다. 공개 PMG와 적응 PMG는 네 logits를 더한 뒤 softmax를 적용한다. 웹캠 적응 모델은 중앙 정사각형, 스마트폰 적응 모델은 EXIF 방향과 ICC 색상 처리까지 확인한다. VLM은 자체 processor를 사용한다. 공개 공식 색인과 별도의 적응 가중치의 클래스·해시를 각각 확인한다. [모델 사용 계약](https://github.com/Phjrab/mediflow-datasets/blob/d52bd95e4b6417ad39aa4550eaaf257dd40d29ed/results/MODEL_USAGE.md) · [공개 후보 색인](https://github.com/Phjrab/mediflow-datasets/blob/d52bd95e4b6417ad39aa4550eaaf257dd40d29ed/results/PUBLIC_MODEL_SELECTION_20260928.json) · [장비 적응 패키지](https://github.com/Phjrab/mediflow-datasets/blob/d52bd95e4b6417ad39aa4550eaaf257dd40d29ed/results/camera_adaptation_packages_20261111/package_index.json) · [스마트폰 전처리](https://github.com/Phjrab/mediflow-datasets/blob/d52bd95e4b6417ad39aa4550eaaf257dd40d29ed/results/smartphone_adaptation_package_20261112/package/preprocessing.json)

## 같은 표본에서의 사진 VLM 평가

2026-11-28 Qwen3.5-2B 사진 SFT 최종 어댑터와 자동 라벨 교사 분류기를 비교한 312장이다. 두피·얼굴·피부는 원 데이터의 클래스 균형 표본과 데이터셋 라벨을 사용했다. 사진 SFT의 채택 학습·검증 자료는 교사 자동 라벨이며, 검증 loss는 이 라벨에 대한 적합도를 나타낸다. 환자 단위 독립성, 실제 장비 입력, 임상 성능은 별도 검증이 필요하다. [홀드아웃 집계](https://github.com/Phjrab/mediflow-medvlm/blob/018d673b2815c8f9b7cc44952a4b012109d11dbc/results/kiosk-heldout-20261128/README.md)

| 영역 | 표본 | VLM 기준 라벨 일치 | 기존 분류기 기준 라벨 일치 |
| --- | ---: | ---: | ---: |
| 두피 | 150 | 93/150 (62.0%) | 111/150 (74.0%) |
| 얼굴 | 50 | 42/50 (84.0%) | 46/50 (92.0%) |
| 피부 병변 | 80 | 78/80 (97.5%) | 78/80 (97.5%) |
| 외안부 | 32 | 기준 라벨 없음 | 기준 라벨 없음 |

외안부 18/32 (56.25%)는 두 모델의 출력 일치율이다. 두피에는 양호 기준 표본이 없었다. 두피와 얼굴의 결과, 피부의 동률, 설명과 분류의 역할 분리를 함께 고려해 기본 경로는 전문 분류기+LLM부터 검증하는 방안을 제안한다.

## 복수 후보의 선택 정책

| 방식 | 이점과 검증 비용 | 제안 |
| --- | --- | --- |
| 부문별 기본 모델과 운영자 수동 변경 | 적용과 문제 재현이 쉽다. 장비 변경 시 운영자 확인이 필요하다. | 첫 연결의 초기 권고안. 일반 이용자는 검사 부문을 선택한다. 직접 모델을 고르는 UX는 선택권을 넓히지만 촬영 조건과 클래스 차이를 설명해야 한다. |
| 호환 후보 내 성능·경량 정책 | 같은 과제의 6종 성능 우선/경량 후보부터 비교할 수 있다. 대상 장비의 정확도·지연·메모리 기준이 필요하다. | 장비·부위·배율·`task_id`·라벨·전처리·런타임 호환을 먼저 판정한다. 검증된 지표로 후보를 좁힌다. |
| 연구 화면에서 동일 입력 비교 | 후보와 불일치의 근거를 볼 수 있다. 계산 비용, 순서와 결과 노출 기준이 필요하다. | 실험으로만 비교하고 결과마다 실행 모델과 버전을 보존한다. 앙상블은 별도 검증 주제다. |

Hair 5종과 6종은 서로 다른 과제로 등록한다. 정상 클래스가 없는 후보에서 정상·양호 결과는 생성할 수 없다. 날짜가 최신인 적응 가중치와 서로 다른 모델의 최고 softmax 점수는 기본 후보를 고르는 기준으로 쓰지 않는다. 운영 장비에서 선택한 후보가 없거나 호환되지 않으면 명시적 실패를 반환한다. 기존 데이터셋 패키지 선택, .10의 관리자 수동 선택, 제안하는 서비스 정책 라우터는 각각 구현 범위가 다르다. [선택 이력과 오류 계약](INTEGRATION_CONTRACT_DRAFT.md)
