# MediFlow Kiosk

MediFlow는 NVIDIA Jetson에서 안구·피부·두피 사진을 분류하고, 문진과 검사 결과를 함께 보여 주는 연구용 스크리닝 키오스크입니다. 이용자는 검사 선택 → 문진 → 촬영 또는 업로드 → 결과 → 보고서 순서로 진행합니다. 관리자 화면에서는 장비에서 사용할 사진 모델과 설명 서비스를 설정합니다. 선별 결과의 임상적 해석은 의료 전문가의 판단이 필요합니다.

| 검사 시작 | 관리자 연구 화면 |
| --- | --- |
| ![합성 입력을 사용한 Guided Screening 시작 화면](docs/ui-redesign/captures/after-start.png) | ![합성 입력을 사용한 Clinical Operations 연구 화면](docs/ui-redesign/captures/after-research.png) |

위 이미지는 2026년 10월 당시의 Jinja 템플릿에 합성 입력을 넣어 만든 화면입니다. [화면 목록과 검증 범위](docs/ui-redesign/VALIDATION.md)

## 현재 동작하는 기능

| 기능 | 동작과 사용 조건 |
| --- | --- |
| 안구 스크리닝 | 웹캠 프레임이나 업로드 사진에서 MediaPipe Face Mesh로 눈 영역을 찾습니다. EfficientNet-B0가 좌·우 눈을 각각 5개 클래스로 분류하고 결과와 Grad-CAM을 표시합니다. [안구 처리 모듈](modules) |
| 피부·두피 스크리닝 | 카탈로그에는 피부 모델 6개와 두피 모델 5개가 있습니다. 피부 촬영 화면은 설치된 모델에 따라 얼굴 웹캠, 스마트폰 사진, USB 현미경 중 가능한 입력을 제시합니다. 두피 모델의 입력은 USB 현미경 사진입니다. 관리자 선택 모델이나 실행 환경이 준비되지 않으면 해당 검사를 비활성화합니다. [모델 카탈로그](config/photo_models.json) · [입력 선택 규칙](utils/photo_models.py) |
| 문진·결과·보고서 | 현재 검사에 속하는 문진, 사진, 분류 결과와 생성된 경우의 소견을 모아 화면용 문서와 PDF를 만듭니다. 세션 소유자와 결과 버전을 확인하므로 재촬영 중 만들어진 이전 보고서는 다시 요청해야 합니다. PDF 출력에는 헤드리스 Chromium 또는 Chrome이 필요합니다. [보고서 생성](utils/screening_report.py) · [세션 및 버전 검사](utils/screening_report_routes.py) |
| 결과 상담 | 현재 검사의 기록을 바탕으로 후속 질문에 답합니다. 설명 서비스는 설정한 로컬 LLM, OpenAI 또는 Gemini를 사용합니다. 로컬 연결 실패 시 오류를 반환하며, 일부 검사별 안내는 저장된 검사 기록과 안내 규칙으로 생성합니다. [상담 처리](utils/screening_guidance.py) · [모델 호출 설정](utils/llm_client.py) |
| 관리자·연구 | 관리자 설정에서 촬영 장비, 모델과 추론 설정을 관리합니다. 관리자의 MedGemma 연구 실험은 사용자용 분류·보고서와 별도 경로에서 저장·비교합니다. [로컬 AI 운영 안내](docs/LOCAL_AI_RUNBOOK.md) · [실험 프로토콜](docs/AI_EXPERIMENT_PROTOCOL.md) |

분류 결과는 촬영 조건과 모델의 지원 클래스에 따라 달라집니다. 2026년 9월의 장비 기록에서는 합성 이미지 한 장으로 E0~E4 작업이 모두 완료됐습니다. 기준 라벨이 없어 민감도·특이도 등 임상 성능은 산출하지 않았습니다. 실제 촬영 환경에서의 분류 정확도와 장시간 안정성은 별도 검증 대상입니다. [합성 장비 실험 결과](docs/agent/evidence/jetson-a-synthetic-e0-e4-2026-09-21.json) · [후속 모델 평가 계획](docs/integration/OPEN_DECISIONS_AND_PHASES.md)

## 개발 PC에서 화면 실행

macOS 또는 Linux용 명령입니다. 이 예시는 macOS arm64와 Python 3.13.2의 새 가상환경에서 확인했습니다. 아래 명령은 저장소 루트에서 실행합니다. 미리보기에는 Flask와 Pillow만 필요합니다. 모델, 카메라, 운영 DB 없이 임시 SQLite와 합성 이미지로 화면을 열 수 있습니다. [미리보기 서버](scripts/ui_preview.py)

```bash
python3 -m venv .venv
.venv/bin/python -m pip install Flask==3.1.3 Pillow==12.1.1
.venv/bin/python scripts/ui_preview.py
```

브라우저에서 [로컬 미리보기](http://localhost:5097/)를 열고 검사 선택 화면으로 이동합니다. 종료하려면 터미널에서 Ctrl+C를 누릅니다. 미리보기의 카메라 프레임과 API 응답은 합성 데이터이며, 실제 모델 추론과 외부 서비스 연결은 장비 환경에서 확인합니다.

같은 가상환경에서 검사 보고서 테스트를 실행할 수 있습니다. 이 테스트는 임시 검사 DB와 PDF 변환 대역을 사용해 화면·인쇄용 내용의 일치, 다른 세션의 접근 거절, 재촬영 도중 이전 결과의 폐기를 확인합니다. [보고서 테스트](tests/test_screening_document.py)

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_screening_document.py' -v
```

## Jetson에 설치하고 실행하기

장비용 경로는 JetPack/L4T의 aarch64 Ubuntu, Python 3, CUDA용 PyTorch·torchvision, OpenCV, USB UVC 웹캠 또는 현미경을 전제로 합니다. 설치기는 5 GiB 이상의 여유 공간을 확인합니다. 고정 의존성 파일에는 L4T R36.4.7과 Python 3.10.12가 검증 환경으로 기록돼 있습니다. 아래 장비별 설치·CUDA·USB 동작은 해당 구성을 갖춘 Jetson에서 확인합니다. 이번 점검에서는 macOS에서 설치기 옵션과 셸 구문을 확인했습니다. [Jetson 의존성](requirements_jetson.txt) · [USB·GPU 설치 및 운용 안내](docs/JETSON_USB_GPU_RUNBOOK.md)

1. 저장소 루트에서 다음 도움말로 설치 옵션을 확인합니다. 장비에서는 일반 사용자로 설치기를 실행합니다. 기존 PyTorch·torchvision이 CUDA 검사를 통과하면 재사용하며, 새 설치가 필요하면 JetPack에 맞는 wheel을 각각 `--torch-wheel`, `--torchvision-wheel`로 지정합니다. [설치기](scripts/install_jetson.sh)

   ```bash
   bash scripts/install_jetson.sh --help
   ```

   호환 CUDA PyTorch가 준비된 Jetson에서 실제로 설치하는 명령입니다.

   ```bash
   bash scripts/install_jetson.sh
   ```

2. 웹캠과 현미경의 장치 인덱스를 `.env`의 `CAMERA_DEVICE_INDEX`, `MICROSCOPE_CAMERA_DEVICE_INDEX`에 맞춥니다. 설치기는 기존 `.env`를 보존합니다. 식별 이력에 사용하는 `HASH_PEPPER`도 갱신 시 유지합니다. 설치 마지막의 사전점검은 CUDA 연산, 안구 체크포인트, USB 프레임과 임시 DB를 검사합니다. 카메라 연결 전에 `--allow-no-camera`를 사용했다면 장치를 연결한 뒤 전체 점검을 다시 실행합니다. [설정 예제](.env.example) · [장비 사전점검](scripts/jetson_preflight.py)

3. 설치기가 등록한 `mediflow-kiosk`의 `start`로 키오스크와 브리지를 시작합니다. 키오스크는 기본 포트 5000, 브리지는 5001을 사용합니다. `status`로 프로세스를 확인하고, 웹의 `/status`에서 요청한 GPU와 모델이 올라간 장치, 선택 기능 상태를 확인합니다. 로그 조회는 `logs`, 재시작은 `restart`, 종료는 `stop`입니다. 서비스는 수동으로 시작합니다. [서비스 관리자](scripts/mediflow-kiosk)

   설치와 카메라 연결을 마친 Jetson에서 실행합니다.

   ```bash
   bash scripts/jetson_preflight.sh
   mediflow-kiosk start
   mediflow-kiosk status
   ```

4. 실제 검사 PDF를 출력할 장비에는 Chromium 계열 브라우저와 한글 글꼴을 준비합니다. PDF·카카오 공유용 브리지와 일반 LLM은 필요한 기능에 맞춰 별도로 설정합니다. 카카오 설정과 채팅 키는 저장소에 추가하지 않습니다. [보고서 출력](utils/screening_report.py) · [브리지](database/app.py)

**피부·두피 모델 설치.** 안구 모델은 저장소의 체크포인트를 사용합니다. 피부·두피 사진 모델은 별도 설치 대상입니다. CPU용 사진 분류 하위 프로세스를 위해 `runtime/photo-worker`에 호환 Python 환경과 TensorFlow 2.20.0, Keras 3.13.2, Pillow를 준비합니다. 다른 환경을 쓰면 `PHOTO_MODEL_PYTHON`으로 해당 Python 실행 파일을 지정합니다. 아래 설치기는 카탈로그에 고정된 버전의 모델 파일을 내려받아 크기와 SHA-256을 검증하고 `runtime/photo_models/`에 저장합니다. 로컬 데이터셋 복제본은 `--source`로 지정할 수 있습니다. 관리자 설정에서 검사별 모델을 선택하고 저장하면 다음 분석부터 적용됩니다. [설치기](scripts/install_photo_models.py) · [사진 추론](utils/photo_inference.py)

```bash
python3 scripts/install_photo_models.py
```

Raspberry Pi 5에서 ONNX Runtime으로 안구 추론 API를 시험하는 절차도 제공합니다. 이 경로의 진입점은 `server.py`이며, Jetson 전체 키오스크의 진입점은 `eye_server.py`입니다. [Raspberry Pi 5 실행 안내](docs/RPI5_UBUNTU_RUNBOOK.md)

## 코드와 데이터 위치

| 경로 | 용도 |
| --- | --- |
| [eye_server.py](eye_server.py), [web/](web) | 키오스크와 모바일 UI, 문진·검사·상담·관리자 API. 이용자 시작 화면은 `/`, 검사 선택은 `/screening`, 관리자 설정은 `/admin/config`입니다. |
| [modules/](modules), [models/](models), [inference/](inference) | 눈 검출·분류·Grad-CAM, 체크포인트와 플랫폼별 추론 백엔드 |
| [config/](config), [utils/](utils) | 검사·모델 카탈로그, 촬영 입력 처리, 상담 및 검사별 보고서 생성 |
| [database/](database), [database/schema.sql](database/schema.sql) | 사용자·세션·문진·이력을 담는 SQLite 스키마와 공유 브리지 |
| [services/](services), [experiments/](experiments) | 관리 서비스, 로컬 LLM·MedGemma 연동, 연구 실험 |
| [scripts/](scripts), [tests/](tests), [docs/integration/](docs/integration) | 설치·점검·미리보기 도구, 회귀 테스트, 후속 모델 통합 계획 |

장기 이력 DB는 `database/database.db`, 현재 검사와 보고서 버전을 관리하는 임시 저장소는 `runtime/private-screening/current.sqlite`입니다. `.env`, 운영 DB, 사용자 촬영 이미지, 보고서 및 런타임 로그는 로컬에서 관리합니다. [이력 저장소](database/db.py) · [현재 검사 저장소](utils/screening_exam.py) · [Git 제외 목록](.gitignore)

## 운영 점검

웹과 브리지의 로그는 `runtime/log/eye_server.log`와 `runtime/log/kakao_app.log`에 기록됩니다. 관리자 세션에는 `EYE_APP_SECRET_KEY`와 `ADMIN_LOGIN_PASSWORD`를 설정하고, 로컬 LLM의 주소·모델·인증 방식은 운영 안내에 따라 지정합니다. [환경 설정 예제](.env.example) · [서비스 관리자](scripts/mediflow-kiosk) · [로컬 AI 운영 안내](docs/LOCAL_AI_RUNBOOK.md)

| 증상 | 확인할 항목 |
| --- | --- |
| CUDA 시작 오류 | JetPack과 torch·torchvision wheel 조합, `TORCH_DEVICE` 설정, `/status`의 모델 장치. CPU 개발 환경은 `TORCH_DEVICE=cpu`를 명시합니다. |
| 카메라에서 프레임을 받지 못함 | 웹캠·현미경 인덱스, UVC 장치 권한과 지원 포맷 |
| 상담이나 공유를 사용할 수 없음 | 선택한 LLM 제공자의 설정과 준비 상태, 카카오 브리지의 인증 설정. 비밀값은 장비의 로컬 설정에 둡니다. |
| PDF의 한글 출력 오류 | Chromium 계열 브라우저와 한글 글꼴 설치 상태 |

전체 회귀 검사는 앱 의존성과 [개발용 테스트 도구](requirements-dev.txt)를 설치한 환경에서 실행합니다. 2026년 12월 통합 검증에서 macOS CPU로 pytest 272개와 하위 검사 50개가 통과했고, Linux 전용 검사 1개를 건너뛰었습니다. 합성 브라우저에서 기능 22개와 타이포그래피 41개를 확인했습니다. [검사 결과와 검증 범위](docs/maintenance/branch-cleanup-20261205.md)

```bash
python -m unittest discover -s tests -v
python -m pytest -q
```

## 브랜치 정책

`main`을 통합 기준으로 사용합니다. 변경은 목적별 작업 브랜치에서 검증하고 PR을 통해 병합합니다. 정리 대상 브랜치는 삭제 전에 `archive/<브랜치명>` 태그로 마지막 커밋을 보존합니다. [12월 정리 기록](docs/maintenance/branch-cleanup-20261205.md)
