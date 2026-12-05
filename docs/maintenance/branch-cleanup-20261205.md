# mediflow-kiosk-core 브랜치 정리 · 2026-12-05

대상은 공개 저장소 [Phjrab/mediflow-kiosk-core](https://github.com/Phjrab/mediflow-kiosk-core)다. 시작 시 원격 브랜치 10개(기본 브랜치 포함), main `7e3b24f`, 열린 PR 1개(#12)를 확인했다. 브랜치 수는 `refs/heads/*`만 센다.

## 브랜치별 판단

| 브랜치 | 분류 | 조치 | 백업 태그 | 관련 PR | 근거 |
|---|---|---|---|---|---|
| `main` | 기본 | 유지 | — | — | 시작 tip `7e3b24f` |
| `agent/unify-database-schema` | MERGED | 삭제 | `archive/agent/unify-database-schema` | [#2](https://github.com/Phjrab/mediflow-kiosk-core/pull/2), [#3](https://github.com/Phjrab/mediflow-kiosk-core/pull/3) | `e0eb29c`가 시작 main의 조상 |
| `codex/local-ai-shadow-experiments` | MERGED | 삭제 | `archive/codex/local-ai-shadow-experiments` | — | `2ccd9f1`이 시작 main의 조상 |
| `codex/local-llm-operational` | MERGED | 삭제 | `archive/codex/local-llm-operational` | — | `6ee537f`가 시작 main의 조상 |
| `codex/merge-a-deploy` | MERGED | 삭제 | `archive/codex/merge-a-deploy` | — | `9b9625a`가 시작 main의 조상 |
| `codex/kiosk-integration-planning-20261129` | EQUIV | 삭제 | `archive/codex/kiosk-integration-planning-20261129` | [#11](https://github.com/Phjrab/mediflow-kiosk-core/pull/11) | `5718093`의 유일한 패치가 git cherry에서 ‘−’. 시작 main과 tree도 동일 |
| `archive/local-cleanup-20261111` | OPEN | 태그 보존 후 삭제 | `archive/archive/local-cleanup-20261111` | — | `01df9cf` 고유 변경은 2개 작업 기록 28줄. 9월 29일 모델 체크섬 3개 및 Mac 샘플 추론 6건을 기록했다. 원본 추론 결과는 Git에 없고 원격 게이트 완료 기록도 없다. 11월 통합 계획이 별도로 main에 있다. |
| `codex/ui-mediflow-guided-screening` | OPEN → MERGED | PR 병합·삭제 | `archive/codex/ui-mediflow-guided-screening` | [#13](https://github.com/Phjrab/mediflow-kiosk-core/pull/13) | `3d5798d`, 시작 main 대비 +6/−1. Guided UI와 글꼴·카메라 회귀 검사 |
| `codex/admin-control-a-deploy` | CONTAINED → MERGED | #12를 통해 병합·삭제 | `archive/codex/admin-control-a-deploy` | [#12](https://github.com/Phjrab/mediflow-kiosk-core/pull/12) | `4b87d9e`, +2/−51. #12의 기존 base이며 원래 head의 조상 |
| `codex/kiosk-screening-reports-chat` | OPEN → MERGED | 기존 PR을 main으로 변경·병합·삭제 | `archive/codex/kiosk-screening-reports-chat` | [#12](https://github.com/Phjrab/mediflow-kiosk-core/pull/12) | 시작 `76f3295`(+3/−51), 삭제 직전 `110cdba`. 원래 커밋을 조상으로 보존 |
| `chore/branch-consolidation-20261205` | 작업 중 생성 → MERGED | PR 병합·삭제 | `archive/chore/branch-consolidation-20261205` | [#13](https://github.com/Phjrab/mediflow-kiosk-core/pull/13) | 임시 통합 브랜치 `d9bdaed` |

**원격 브랜치 10개 → 1개(main).** 초기 브랜치 9개와 #13의 임시 브랜치 1개의 삭제 직후 원격 refs로 확인했다. 병합 순서는 [#13](https://github.com/Phjrab/mediflow-kiosk-core/pull/13) (`e9dcf05`) → [#12](https://github.com/Phjrab/mediflow-kiosk-core/pull/12) (`5984c13`)이다. 기능 통합 보류 및 미해결 충돌은 0건이다. 이 수치는 기능 브랜치 정리 시점의 집계다. 이 보고서의 PR용 `docs/branch-cleanup-20261205`는 병합 후 `archive/docs/branch-cleanup-20261205`로 백업·회수하며, 후속 README 검토 PR은 별도 작업이다.

## UI 경로와 병합 순서

각 브랜치와 시작 main의 공통 조상부터 변경된 경로를 비교했다. Guided UI는 199개, reports/chat은 75개이며 42개가 겹친다. 겹치는 경로에는 `eye_server.py`, 검사 선택·문진·촬영·결과·HTML/PDF 보고서 템플릿, 채팅·번역 JavaScript, 공통 스타일·글꼴 및 카메라 회귀 검사가 있다.

1. Guided UI는 시작 main보다 1커밋 뒤, 6커밋 앞이었고 충돌 없이 통합됐다. 글꼴 라이선스에는 변경분 공백 검사에서 잡힌 후행 공백 한 글자만 정리했다.
2. Reports/chat은 시작 main보다 51커밋 뒤, 3커밋 앞이었다. 그중 2개가 기존 PR #12의 base인 배포 브랜치 이력이다. 배포 커밋 `4b87d9e`가 guided 소스 `625f1d4`의 41개 경로를 이미 반영했다. 두 UI tip을 바로 병합하면 17개 경로가 충돌한다. Guided UI에 배포 base를 먼저 병합한 가상 트리의 SHA는 병합 전후 동일했다. 이 조상을 연결하고 reports/chat을 병합하면 README와 `utils/llm_client.py`만 충돌한다.
3. README에서는 9월의 점검 표와 11월의 사진 검사 정보를 날짜별로 보존했다. LLM 클라이언트에는 main의 실행 모델·프롬프트 검증과 기존 반환 형식을 유지하면서 reports/chat의 최근 3개 문답 전달을 결합했다. 관리자 인증 검사는 새 사진 모델 목록 의존성을 합성 fixture로 주입한다. 최종 README 일괄 개정은 별도 단계다.

## 삭제 검증

각 원격 브랜치와 `archive/<원래 이름>` 태그가 같은 SHA를 가리키는지 조회했다. 삭제 직전 모든 열린 PR의 head와 base를 확인하고 예상 SHA를 지정한 lease로 삭제했다. 삭제 직후 원격 head가 사라졌고 해당 태그의 SHA가 유지됐는지 다시 확인했다.

## 검사 결과

macOS arm64, CPU, 임시 DB와 합성 loopback에서 검사했다. Jetson 운영 서버, 환자 데이터, 실장비는 사용하지 않았다. 두 PR 모두 GitHub에서 등록된 Actions 워크플로나 필수 검사가 없었다.

| 검사 | Guided UI #13, `d9bdaed` | Reports/chat #12, `110cdba` |
|---|---|---|
| pytest 9.1.1 / Python 3.12 | 250 통과, 1 skip, 하위 검사 47 통과 | 272 통과, 1 skip, 하위 검사 50 통과 |
| unittest | 249 통과, 1 skip | 263 통과, 1 skip |
| Chromium 기능 검사 | 22/22 | 22/22, 검사 ID와 업로드 버전 연속성 포함 |
| 타이포그래피 | 원래 글꼴 변경 전후 DOM·동작 27/27 | 브라우저 화면 41/41, #12 원본 대비 템플릿·타임아웃 의미 28/28 |
| 구문 및 변경분 검사 | compileall, JS, 셸 4개, git diff --check 통과 | 동일 항목 통과 |

각 Python 실행에서 건너뛴 1건은 Linux `/proc` 전용 검사다. pytest 양쪽 실행에서 protobuf 의존성의 사용 중단 예정 경고 2건이 있었다. 최초 테스트 환경의 샌드박스 loopback 및 의존성 불일치는 임시 Python 환경과 로컬 fixture 서버로 해소했다. #13 테스트 환경에서 보조 `pip check`는 MediaPipe wheel의 macOS 플랫폼 메타데이터 경고를 냈으며 해당 wheel의 arm64 바이너리로 Face Mesh와 전체 pytest를 실행했다.

### UI 정책 결정과 재검증

- 새 문진의 제출 버튼이 48px여서 기존 여섯 화면 크기 검사가 실패했다. 사용자 결정으로 버튼을 56px로 통일했다.
- 별도 브라우저 타이포그래피 검사에서 통합 문진의 한 줄 필드는 42px, 안구 문진은 44px로 측정되어 41건 중 6건이 실패했다. 사용자 결정으로 환자용 한 줄 입력·선택 필드에 56px를 적용했다. 여섯 실패 화면 모두 재측정에서 56px였고 41건 전체가 통과했다. 두 문진의 한 줄 필드 25개를 여섯 화면 크기에서 별도로 측정한 150건도 모두 56px였다. 관리자 필드는 기존 44px 기준으로 검증했다.
- 10월 글꼴 패치 전용 DOM 비교의 기본 기준점에는 11월에 추가된 보고서 템플릿이 없다. #13에서는 원래 기준점을, #12에서는 원래 reports/chat 소스를 사용해 두 변경의 목적에 맞게 DOM 보존을 확인했다.
